"""Loading the Favorita CSVs and building the working subset.

The full train.csv has ~3M rows (54 stores x 33 families x ~1,700 days). We keep a
fixed subset of stores and families so every model trains in seconds.

Usage (from the ``demand-forecast`` directory):
    python -m src.data
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
SUBSET_PATH = PROCESSED_DIR / "subset.parquet"

REQUIRED_FILES = ("train.csv", "stores.csv", "oil.csv", "holidays_events.csv")
# A run of >= MIN_GAP_RUN open days below GAP_LEVEL x series median is a recording gap.
MIN_GAP_RUN = 7
GAP_LEVEL = 0.05
# Outlier: log-scale robust z-score above OUTLIER_Z and at least OUTLIER_MIN_RATIO x the local median.
OUTLIER_WINDOW = 57
OUTLIER_Z = 6
OUTLIER_MIN_RATIO = 5

# Open since 2013, spread over 8 cities and all 5 store types (A-E).
STORES: list[int] = [44, 3, 51, 11, 39, 38, 40, 43]
# Large food families plus PRODUCE (late tracking) and LIQUOR (strong weekly/holiday effects).
FAMILIES: list[str] = [
    "GROCERY I",
    "BEVERAGES",
    "PRODUCE",
    "CLEANING",
    "DAIRY",
    "BREAD/BAKERY",
    "MEATS",
    "LIQUOR,WINE,BEER",
]


def check_raw_files(raw_dir: Path = RAW_DIR) -> None:
    missing = [f for f in REQUIRED_FILES if not (raw_dir / f).is_file()]
    if missing:
        raise SystemExit(f"Missing files in {raw_dir}: {missing}. See data/raw/README.md.")


def load_raw(raw_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    check_raw_files(raw_dir)
    return {
        "train": pd.read_csv(raw_dir / "train.csv", parse_dates=["date"]),
        "stores": pd.read_csv(raw_dir / "stores.csv"),
        "oil": pd.read_csv(raw_dir / "oil.csv", parse_dates=["date"]),
        "holidays": pd.read_csv(raw_dir / "holidays_events.csv", parse_dates=["date"]),
    }


def daily_oil(oil: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    """WTI price on every calendar day: weekends/gaps forward-filled, leading gap back-filled."""
    s = oil.set_index("date")["dcoilwtico"].reindex(pd.date_range(start, end, freq="D"))
    return s.ffill().bfill().rename("oil")


def holiday_name(description: pd.Series) -> pd.Series:
    """Groups day-by-day event rows into one name; Navidad-1 vs Navidad+1 stay distinct."""
    name = description.str.replace(r"^Traslado ", "", regex=True)
    name = name.str.replace(r"^Terremoto Manabi.*", "Terremoto Manabi", regex=True)
    return name.str.replace(r"^Mundial de futbol.*", "Mundial de futbol", regex=True)


def store_holiday_events(holidays: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    """Long table (date, store_nbr, kind, name) of holidays/events that apply to each store.

    A national holiday applies everywhere, a regional one to its state, a local one to
    its city. ``transferred=True`` rows were moved to another date (that date appears as
    type "Transfer") and "Work Day" rows are compensating working Saturdays, so both are
    not days off.
    """
    h = holidays.copy()
    off = h["type"].isin(["Holiday", "Transfer", "Additional", "Bridge"]) & ~h["transferred"]
    h["kind"] = "event"
    h.loc[off, "kind"] = "holiday"
    h = h[off | (h["type"] == "Event")].assign(name=lambda d: holiday_name(d["description"]))

    rows = []
    for _, st in stores.iterrows():
        applies = (
            (h["locale"] == "National")
            | ((h["locale"] == "Regional") & (h["locale_name"] == st["state"]))
            | ((h["locale"] == "Local") & (h["locale_name"] == st["city"]))
        )
        rows.append(h.loc[applies, ["date", "kind", "name"]].assign(store_nbr=st["store_nbr"]))
    return pd.concat(rows, ignore_index=True)[["date", "store_nbr", "kind", "name"]]


def store_holidays(holidays: pd.DataFrame, stores: pd.DataFrame) -> pd.DataFrame:
    """One row per (date, store_nbr) with ``is_holiday`` / ``is_event`` flags."""
    flags = store_holiday_events(holidays, stores).assign(flag=1).pivot_table(
        index=["date", "store_nbr"], columns="kind", values="flag", aggfunc="max", fill_value=0
    )
    flags.columns = [f"is_{c}" for c in flags.columns]
    return flags.reset_index()


def load_holiday_events(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Named holidays for the subset stores (used by Prophet's ``holidays``)."""
    stores = pd.read_csv(raw_dir / "stores.csv")
    holidays = pd.read_csv(raw_dir / "holidays_events.csv", parse_dates=["date"])
    return store_holiday_events(holidays, stores[stores["store_nbr"].isin(STORES)])


def flag_missing(df: pd.DataFrame, min_run: int = MIN_GAP_RUN) -> pd.Series:
    """1 where a value is a recording gap, not real demand.

    Two cases (see notebooks/01_eda.ipynb): days before a series' first sale and runs
    of >= ``min_run`` open days with sales below ``GAP_LEVEL`` x the series median.
    PRODUCE, for example, is ~0 in every store for whole calendar months of 2013-2015
    (exact zeros in some stores, a few units in others). Genuine single-day lows,
    like LIQUOR on Sundays, are kept.
    """

    def per_series(g: pd.DataFrame) -> pd.Series:
        level = GAP_LEVEL * g.loc[g["sales"] > 0, "sales"].median()
        low = g["sales"].lt(level) & g["is_closed"].eq(0)
        untracked = g["sales"].gt(0).cummax().eq(False)
        run_id = low.ne(low.shift()).cumsum()
        long_run = low & low.groupby(run_id).transform("size").ge(min_run)
        return (untracked | long_run).astype(int)

    return df.groupby(["store_nbr", "family"], group_keys=False)[["sales", "is_closed"]].apply(per_series)


def flag_outliers(df: pd.DataFrame) -> pd.Series:
    """1 for single-day spikes that are recording errors.

    Robust z-score on log1p(sales): distance to the centred rolling median divided by
    the rolling MAD. Spiky series (LIQUOR on Saturdays / Dec 31) have a wide MAD and
    are left alone; stable ones are flagged when they jump by > OUTLIER_MIN_RATIO x,
    e.g. MEATS in store 39 reporting ~5,000 instead of ~160 on 25 days of 2016.
    """
    log_sales = np.log1p(df["sales"].where((df["is_closed"] == 0) & (df["is_missing"] == 0)))
    by_series = [df["store_nbr"], df["family"]]

    def rolling_median(s: pd.Series) -> pd.Series:
        return s.rolling(OUTLIER_WINDOW, center=True, min_periods=14).median()

    resid = log_sales - log_sales.groupby(by_series).transform(rolling_median)
    mad = 1.4826 * resid.abs().groupby(by_series).transform(rolling_median)
    return ((resid > OUTLIER_Z * mad) & (resid > np.log(OUTLIER_MIN_RATIO))).astype(int)


def flag_store_closed(df: pd.DataFrame) -> pd.Series:
    """1 on days a store sold nothing in every family (Jan 1, temporary closures)."""
    total = df.groupby(["store_nbr", "date"])["sales"].transform("sum")
    return ((df["is_closed"] == 1) | (total == 0)).astype(int)


def build_subset(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Long frame: one row per (date, store_nbr, family) on a full daily calendar.

    Dates missing from train.csv (stores are closed on Dec 25) are added with
    ``sales=0`` and ``is_closed=1`` so every series has an unbroken daily index.
    Recording gaps and outliers keep their value but get ``is_missing=1``; models
    neither train nor get scored on those rows.
    """
    raw = load_raw(raw_dir)
    train = raw["train"]
    train = train[train["store_nbr"].isin(STORES) & train["family"].isin(FAMILIES)]
    start, end = train["date"].min(), train["date"].max()

    calendar = pd.MultiIndex.from_product(
        [pd.date_range(start, end, freq="D"), STORES, FAMILIES],
        names=["date", "store_nbr", "family"],
    )
    df = train.set_index(["date", "store_nbr", "family"])[["sales", "onpromotion"]].reindex(calendar)
    df["is_closed"] = df["sales"].isna().astype(int)
    df = df.fillna({"sales": 0.0, "onpromotion": 0}).reset_index()
    df["onpromotion"] = df["onpromotion"].astype(int)

    stores = raw["stores"][raw["stores"]["store_nbr"].isin(STORES)]
    df = df.merge(stores, on="store_nbr", how="left")
    df = df.merge(daily_oil(raw["oil"], start, end), left_on="date", right_index=True, how="left")
    df = df.merge(store_holidays(raw["holidays"], stores), on=["date", "store_nbr"], how="left")
    for col in ("is_holiday", "is_event"):
        df[col] = df[col].fillna(0).astype(int)
    df = df.sort_values(["store_nbr", "family", "date"]).reset_index(drop=True)
    df["is_closed"] = flag_store_closed(df)
    df["is_missing"] = flag_missing(df)
    df["is_outlier"] = flag_outliers(df)
    df["is_missing"] = df["is_missing"] | df["is_outlier"]
    return df


def load_promo_plan(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Planned ``onpromotion`` for 2017-08-16..31 from Kaggle's test.csv (empty if absent)."""
    path = raw_dir / "test.csv"
    if not path.is_file():
        return pd.DataFrame(columns=["date", "store_nbr", "family", "onpromotion"])
    plan = pd.read_csv(path, parse_dates=["date"])
    plan = plan[plan["store_nbr"].isin(STORES) & plan["family"].isin(FAMILIES)]
    return plan[["date", "store_nbr", "family", "onpromotion"]].reset_index(drop=True)


def load_subset(rebuild: bool = False) -> pd.DataFrame:
    """Cached subset; built from the raw CSVs on first call."""
    if rebuild or not SUBSET_PATH.is_file():
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        build_subset().to_parquet(SUBSET_PATH, index=False)
    return pd.read_parquet(SUBSET_PATH)


if __name__ == "__main__":
    frame = load_subset(rebuild=True)
    print(
        f"Saved {SUBSET_PATH}: {len(frame):,} rows, "
        f"{frame.groupby(['store_nbr', 'family']).ngroups} series, "
        f"{frame['date'].min().date()} .. {frame['date'].max().date()}"
    )

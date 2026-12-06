"""Feature engineering shared by training and forecasting.

Lag features are computed on a wide (date x series) matrix of log1p(sales) in which
closed days and recording gaps are NaN. The same ``lag_features`` call is used to
build the training set and, step by step, the recursive forecast, so training and
serving see identical features.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import FAMILIES, STORES

SERIES = ["store_nbr", "family"]

# Sunday LIQUOR sales are ~0 until this date and normal afterwards (notebooks/01_eda.ipynb).
DRY_SUNDAY_END = pd.Timestamp("2016-05-15")
STORE_TYPES = ["A", "B", "C", "D", "E"]


@dataclass(frozen=True)
class LagSpec:
    """Which past values feed the model.

    ``recursive`` uses lags 1/7/14/28 and needs its own predictions for h > 1.
    ``direct`` only looks >= 28 days back, so a 28-day horizon never needs a
    value that is unknown at the forecast origin.
    """

    lags: tuple[int, ...]
    roll_shift: int
    roll_windows: tuple[int, ...]
    dow_lags: tuple[int, ...]

    @property
    def min_lag(self) -> int:
        return min(self.lags + (self.roll_shift,) + self.dow_lags)


LAG_SPECS: dict[str, LagSpec] = {
    "recursive": LagSpec(lags=(1, 7, 14, 28), roll_shift=1, roll_windows=(7, 28), dow_lags=(7, 14, 21, 28)),
    "direct": LagSpec(lags=(28, 35, 42, 56), roll_shift=28, roll_windows=(7, 28), dow_lags=(28, 35, 42, 49)),
}
CONTEXT_DAYS = 64  # history needed to compute every lag / rolling window


def add_calendar(df: pd.DataFrame) -> pd.DataFrame:
    """Adds ``dry_sunday`` and ``log_promo``; works on history and future rows alike."""
    out = df.copy()
    out["dry_sunday"] = ((out["date"].dt.day_of_week == 6) & (out["date"] < DRY_SUNDAY_END)).astype(int)
    out["log_promo"] = np.log1p(out["onpromotion"])
    return out


def to_wide(df: pd.DataFrame, values: pd.Series) -> pd.DataFrame:
    """Pivot ``values`` (aligned with ``df``) to a full daily date x (store, family) matrix."""
    wide = pd.DataFrame(
        {"date": df["date"].values, "store_nbr": df["store_nbr"].values,
         "family": df["family"].values, "v": np.asarray(values, dtype=float)}
    ).pivot(index="date", columns=SERIES, values="v")
    full = pd.date_range(wide.index.min(), wide.index.max(), freq="D")
    return wide.reindex(full)


def log_sales_wide(df: pd.DataFrame, sales: pd.Series | None = None) -> pd.DataFrame:
    """log1p(sales) with closed days and recording gaps set to NaN."""
    s = df["sales"] if sales is None else sales
    valid = (df["is_closed"] == 0) & (df["is_missing"] == 0)
    return to_wide(df, np.log1p(s.where(valid)))


def _stack(wide: pd.DataFrame, name: str) -> pd.Series:
    dates = np.repeat(wide.index.values, wide.shape[1])
    stores = np.tile(wide.columns.get_level_values(0).values, wide.shape[0])
    families = np.tile(wide.columns.get_level_values(1).values, wide.shape[0])
    index = pd.MultiIndex.from_arrays([dates, stores, families], names=["date", *SERIES])
    return pd.Series(wide.values.ravel(), index=index, name=name)


def lag_features(log_wide: pd.DataFrame, spec: LagSpec) -> pd.DataFrame:
    """Lags, rolling means/std and same-weekday mean; each row uses only earlier dates."""
    feats = {f"lag_{k}": log_wide.shift(k) for k in spec.lags}
    base = log_wide.shift(spec.roll_shift)
    for w in spec.roll_windows:
        feats[f"roll_mean_{w}"] = base.rolling(w, min_periods=1).mean()
    feats["roll_std_28"] = base.rolling(28, min_periods=7).std()
    dow = np.stack([log_wide.shift(k).values for k in spec.dow_lags])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN slices -> NaN is intended
        dow_mean = np.nanmean(dow, axis=0)
    feats["dow_mean_4w"] = pd.DataFrame(dow_mean, index=log_wide.index, columns=log_wide.columns)
    return pd.concat([_stack(v, k) for k, v in feats.items()], axis=1)


def promo_features(df: pd.DataFrame) -> pd.Series:
    """Promo relative to the series' last-28-day average (promo plans are known in advance)."""
    wide = to_wide(df, df["onpromotion"])
    usual = wide.shift(1).rolling(28, min_periods=1).mean()
    return _stack((wide + 1) / (usual + 1), "promo_rel")


def row_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calendar, promo, holiday and store features for each row of ``df``."""
    d = add_calendar(df)
    out = pd.DataFrame(index=df.index)
    out["store_nbr"] = pd.Categorical(d["store_nbr"], categories=STORES)
    out["family"] = pd.Categorical(d["family"], categories=FAMILIES)
    out["store_type"] = pd.Categorical(d["type"], categories=STORE_TYPES)
    out["cluster"] = d["cluster"].astype(int)
    out["day_of_week"] = d["date"].dt.day_of_week
    out["day_of_month"] = d["date"].dt.day
    out["day_of_year"] = d["date"].dt.day_of_year
    out["month"] = d["date"].dt.month
    for col in ("is_holiday", "is_event", "dry_sunday", "onpromotion", "log_promo"):
        out[col] = d[col]
    return out


def build_features(df: pd.DataFrame, log_wide: pd.DataFrame, spec: LagSpec) -> pd.DataFrame:
    """Full feature matrix aligned with ``df.index``."""
    keys = pd.MultiIndex.from_arrays([df["date"].values, df["store_nbr"].values, df["family"].values])
    lagged = lag_features(log_wide, spec).reindex(keys)
    promo = promo_features(df).reindex(keys)
    out = row_features(df)
    out[lagged.columns] = lagged.values
    out["promo_rel"] = promo.values
    return out

"""Serving helpers shared by ``src.train`` and the API.

* ``SERVED_MODELS`` - the models the API can forecast with;
* ``make_future`` - exogenous rows (promo plan, holidays, closures) after the last date;
* empirical 80 % prediction intervals calibrated on backtest residuals, the same way
  for every model (Prophet's own intervals under-cover, LightGBM has none).
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from .baselines import MovingAverage, SeasonalNaive
from .ensemble import MeanEnsemble
from .evaluate import HORIZON, Forecaster, scored_rows
from .features import SERIES
from .lgbm_model import LightGBMForecaster
from .prophet_model import ProphetForecaster

SERVED_MODELS: dict[str, Callable[[], Forecaster]] = {
    "seasonal_naive": SeasonalNaive,
    "seasonal_mean_4w": lambda: SeasonalNaive(n_weeks=4),
    "moving_average_28": lambda: MovingAverage(28),
    "prophet": ProphetForecaster,
    "lightgbm": LightGBMForecaster,
    "hybrid": lambda: LightGBMForecaster(name="hybrid", base=ProphetForecaster),
    "ensemble_mean": MeanEnsemble,
}

INTERVAL_QUANTILES = (0.1, 0.9)  # 80 % interval
H_BUCKETS = ((1, 7), (8, 14), (15, 21), (22, 28))
CLOSED_DAYS = ("12-25", "01-01")


def h_bucket(h: pd.Series | np.ndarray) -> np.ndarray:
    labels = [f"{a}-{b}" for a, b in H_BUCKETS]
    edges = [b for _, b in H_BUCKETS]
    return np.array(labels)[np.searchsorted(edges, np.asarray(h))]


def log_residuals(results: pd.DataFrame) -> pd.DataFrame:
    rows = scored_rows(results)
    return rows.assign(r=np.log1p(rows["sales"]) - np.log1p(rows["yhat"]), bucket=h_bucket(rows["h"]))


def calibrate_intervals(results: pd.DataFrame) -> dict[str, dict[str, list[float]]]:
    """{family: {h-bucket: [q_low, q_high]}} of log residuals."""
    res = log_residuals(results)
    q = res.groupby(["family", "bucket"])["r"].quantile(list(INTERVAL_QUANTILES)).unstack()
    out: dict[str, dict[str, list[float]]] = {}
    for (family, bucket), row in q.iterrows():
        out.setdefault(family, {})[bucket] = [round(float(v), 5) for v in row.values]
    return out


def apply_intervals(
    yhat: pd.Series, family: pd.Series, h: pd.Series, table: dict[str, dict[str, list[float]]]
) -> tuple[np.ndarray, np.ndarray]:
    buckets = h_bucket(h)
    lo = np.array([table[f][b][0] for f, b in zip(family, buckets)])
    hi = np.array([table[f][b][1] for f, b in zip(family, buckets)])
    base = np.log1p(np.asarray(yhat, dtype=float))
    return np.clip(np.expm1(base + lo), 0, None), np.clip(np.expm1(base + hi), 0, None)


def holdout_coverage(results: pd.DataFrame, n_calib_folds: int) -> float:
    """Coverage (%) on later folds of intervals calibrated on the first ``n_calib_folds``."""
    calib = results[results["fold"] < n_calib_folds]
    test = scored_rows(results[results["fold"] >= n_calib_folds])
    lo, hi = apply_intervals(test["yhat"], test["family"], test["h"], calibrate_intervals(calib))
    return float(100 * ((test["sales"] >= lo) & (test["sales"] <= hi)).mean())


def typical_promo(history: pd.DataFrame, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Promo scenario when no plan is given: same-weekday mean of the last 4 weeks."""
    recent = history[history["date"] > history["date"].max() - pd.Timedelta(days=28)]
    by_dow = (
        recent.assign(dow=recent["date"].dt.day_of_week)
        .groupby([*SERIES, "dow"])["onpromotion"].mean().round().astype(int).rename("typical")
    )
    grid = pd.MultiIndex.from_product([dates, *(sorted(history[c].unique()) for c in SERIES)],
                                      names=["date", *SERIES]).to_frame(index=False)
    grid["dow"] = grid["date"].dt.day_of_week
    return grid.join(by_dow, on=[*SERIES, "dow"]).drop(columns="dow")


def make_future(
    history: pd.DataFrame,
    holiday_flags: pd.DataFrame,
    promo_plan: pd.DataFrame | None = None,
    horizon: int = HORIZON,
) -> pd.DataFrame:
    """Rows for the ``horizon`` days after the last history date, with every column the models use.

    ``onpromotion`` comes from ``promo_plan`` where available, otherwise from ``typical_promo``
    (``promo_source`` says which). Oil is not used by the served models and is carried forward.
    """
    last = history["date"].max()
    dates = pd.date_range(last + pd.Timedelta(days=1), periods=horizon, freq="D")
    future = typical_promo(history, dates)
    future["promo_source"] = "typical"
    if promo_plan is not None and len(promo_plan):
        plan = promo_plan.set_index(["date", *SERIES])["onpromotion"]
        planned = future.set_index(["date", *SERIES]).index.isin(plan.index)
        future.loc[planned, "typical"] = plan.reindex(future.loc[planned].set_index(["date", *SERIES]).index).values
        future.loc[planned, "promo_source"] = "plan"
    future = future.rename(columns={"typical": "onpromotion"})

    stores = history.drop_duplicates("store_nbr")[["store_nbr", "city", "state", "type", "cluster"]]
    future = future.merge(stores, on="store_nbr", how="left")
    future = future.merge(holiday_flags, on=["date", "store_nbr"], how="left")
    for col in ("is_holiday", "is_event"):
        future[col] = future[col].fillna(0).astype(int)
    future["is_closed"] = future["date"].dt.strftime("%m-%d").isin(CLOSED_DAYS).astype(int)
    future["is_missing"] = 0
    future["is_outlier"] = 0
    future["oil"] = float(history.loc[history["date"] == last, "oil"].iloc[0])
    return future.sort_values([*SERIES, "date"]).reset_index(drop=True)

"""Prophet, one model per (store, family), fitted on log1p(sales).

The log target makes Prophet's additive components multiplicative on the original
scale (a holiday adds +x %, not +x units), which matches the EDA.
"""
from __future__ import annotations

import logging
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

# Prophet logs "Importing plotly failed" on import; plotly is not needed here.
logging.getLogger("prophet.plot").disabled = True
from prophet import Prophet  # noqa: E402

from .evaluate import SERIES, TRAIN_START  # noqa: E402
from .features import add_calendar  # noqa: E402

INTERVAL_WIDTH = 0.8
_POOL: ProcessPoolExecutor | None = None

# Regressor groups that can be switched on per experiment.
REGRESSORS: dict[str, list[str]] = {
    "promo": ["log_promo"],
    "holiday": ["is_holiday", "is_event"],
    "dry_sunday": ["dry_sunday"],
    "oil": ["oil"],
}


def _quiet() -> None:
    logging.getLogger("prophet").setLevel(logging.ERROR)
    # cmdstanpy configures its logger lazily on the first fit, so a level would be reset.
    logging.getLogger("cmdstanpy").disabled = True


def _fit_one(model: Prophet, frame: pd.DataFrame) -> Prophet:
    return model.fit(frame)


def _pool(n_jobs: int) -> ProcessPoolExecutor:
    """One worker pool per process, reused across folds (spawning workers on Windows is slow)."""
    global _POOL
    if _POOL is None:
        _POOL = ProcessPoolExecutor(max_workers=os.cpu_count() if n_jobs == -1 else n_jobs, initializer=_quiet)
    return _POOL


class ProphetForecaster:
    def __init__(
        self,
        name: str = "prophet",
        regressors: tuple[str, ...] = ("promo", "holiday", "dry_sunday"),
        named_holidays: pd.DataFrame | None = None,
        train_start: str | pd.Timestamp = TRAIN_START,
        monthly: bool = True,
        changepoint_prior_scale: float = 0.05,
        uncertainty_samples: int = 300,
        n_jobs: int = -1,
    ):
        self.name = name
        self.columns = [c for group in regressors for c in REGRESSORS[group]]
        self.named_holidays = named_holidays
        self.train_start = pd.Timestamp(train_start)
        self.monthly = monthly
        self.changepoint_prior_scale = changepoint_prior_scale
        self.uncertainty_samples = uncertainty_samples
        self.n_jobs = n_jobs

    def _make_model(self, store: int) -> Prophet:
        holidays = None
        if self.named_holidays is not None:
            h = self.named_holidays[self.named_holidays["store_nbr"] == store]
            holidays = h.rename(columns={"date": "ds", "name": "holiday"})[["ds", "holiday"]]
        m = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            holidays=holidays,
            changepoint_prior_scale=self.changepoint_prior_scale,
            interval_width=INTERVAL_WIDTH,
            uncertainty_samples=self.uncertainty_samples,
        )
        if self.monthly:  # payday effect at the start / middle of the month
            m.add_seasonality(name="monthly", period=30.5, fourier_order=5)
        for col in self.columns:
            m.add_regressor(col)
        return m

    def _frame(self, rows: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({"ds": rows["date"].values, **{c: rows[c].values for c in self.columns}})

    def fit(self, history: pd.DataFrame) -> "ProphetForecaster":
        _quiet()
        h = add_calendar(history)
        h = h[(h["date"] >= self.train_start) & (h["is_closed"] == 0) & (h["is_missing"] == 0)]
        # Future oil is unknown at forecast time: carry the last known price forward.
        self.last_date_ = history["date"].max()
        self.last_oil_ = float(history.loc[history["date"] == self.last_date_, "oil"].iloc[0])
        groups = list(h.groupby(SERIES))
        models = [self._make_model(key[0]) for key, _ in groups]
        frames = [self._frame(g).assign(y=np.log1p(g["sales"].values)) for _, g in groups]
        if self.n_jobs == 1:
            fitted = [_fit_one(m, f) for m, f in zip(models, frames)]
        else:
            fitted = list(_pool(self.n_jobs).map(_fit_one, models, frames, chunksize=4))
        self.models_ = {key: m for (key, _), m in zip(groups, fitted)}
        return self

    def predict_log(self, rows: pd.DataFrame, intervals: bool = True) -> pd.DataFrame:
        """Forecast on the log1p scale for any rows (future or in-sample)."""
        f = add_calendar(rows)
        if "oil" in self.columns:
            f["oil"] = np.where(f["date"] > self.last_date_, self.last_oil_, f["oil"])
        cols = ["yhat", "yhat_lower", "yhat_upper"] if intervals and self.uncertainty_samples else ["yhat"]
        n_samples = self.uncertainty_samples if len(cols) > 1 else 0  # point forecasts skip sampling
        parts = []
        for key, g in f.groupby(SERIES):
            model = self.models_[key]
            model.uncertainty_samples = n_samples
            fc = model.predict(self._frame(g))
            parts.append(pd.DataFrame(fc[cols].values, index=g.index, columns=cols))
        return pd.concat(parts).reindex(rows.index)

    def predict(self, future: pd.DataFrame) -> pd.DataFrame:
        return np.expm1(self.predict_log(future))

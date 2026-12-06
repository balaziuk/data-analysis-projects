"""Global LightGBM over all 64 series, plus the Prophet + LightGBM hybrid.

Target is log1p(sales). Two leakage-free strategies (see ``features.LAG_SPECS``):

* ``recursive`` - lags 1/7/14/28. The forecast is produced one day at a time and
  each prediction is written back into the lag matrix, so day h only ever sees
  actuals up to the origin plus its own earlier predictions.
* ``direct`` - every lag is >= 28 days, so the whole 28-day horizon is computed
  from actuals known at the origin. This is the default: in the backtest it is
  slightly better at every horizon (notebooks/04_lightgbm.ipynb).

With ``base`` set (hybrid), Prophet is fitted first and its log forecast is used as
``base_mode="residual"`` - LightGBM learns log1p(sales) - Prophet, forecast = Prophet + residual;
``base_mode="feature"`` - Prophet's forecast is one more input feature (stacking).
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor

from .evaluate import TRAIN_START
from .features import (
    CONTEXT_DAYS,
    LAG_SPECS,
    SERIES,
    build_features,
    lag_features,
    log_sales_wide,
)
from .prophet_model import ProphetForecaster

DEFAULT_PARAMS = dict(
    n_estimators=700,
    learning_rate=0.03,
    num_leaves=63,
    min_child_samples=40,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    reg_lambda=1.0,
    random_state=42,
    n_jobs=-1,
    verbose=-1,
)


class LightGBMForecaster:
    def __init__(
        self,
        name: str = "lightgbm",
        strategy: str = "direct",
        base: Callable[[], ProphetForecaster] | None = None,
        base_mode: str = "residual",
        params: dict | None = None,
        train_start: str | pd.Timestamp = TRAIN_START,
    ):
        self.name = name
        self.strategy = strategy
        self.spec = LAG_SPECS[strategy]
        self.base = base
        self.base_mode = base_mode
        self.params = {**DEFAULT_PARAMS, **(params or {})}
        self.train_start = pd.Timestamp(train_start)

    def fit(self, history: pd.DataFrame) -> "LightGBMForecaster":
        h = history.reset_index(drop=True)
        offset = np.zeros(len(h))
        if self.base is not None:
            self.base_model_ = self.base().fit(h)
            train_rows = h["date"] >= self.base_model_.train_start
            offset[train_rows] = self.base_model_.predict_log(h[train_rows], intervals=False)["yhat"].values

        X = self._with_base(build_features(h, log_sales_wide(h), self.spec), offset)
        y = np.log1p(h["sales"]) - (offset if self._residual else 0.0)
        mask = (h["date"] >= self.train_start) & (h["is_closed"] == 0) & (h["is_missing"] == 0)
        self.features_ = list(X.columns)
        self.model_ = LGBMRegressor(**self.params).fit(X[mask], y[mask])
        self.context_ = h[h["date"] > h["date"].max() - pd.Timedelta(days=CONTEXT_DAYS)]
        return self

    @property
    def _residual(self) -> bool:
        return self.base is not None and self.base_mode == "residual"

    def _with_base(self, X: pd.DataFrame, offset) -> pd.DataFrame:
        if self.base is not None and self.base_mode == "feature":
            X = X.assign(prophet_log=np.asarray(offset))
        return X

    def _offset(self, future: pd.DataFrame) -> np.ndarray:
        if self.base is None:
            return np.zeros(len(future))
        return self.base_model_.predict_log(future, intervals=False)["yhat"].values

    def predict(self, future: pd.DataFrame) -> pd.Series:
        f = future.sort_values(["date", *SERIES])
        frame = pd.concat([self.context_, f.assign(sales=np.nan)], ignore_index=True)
        future_rows = frame.index[len(self.context_):]
        offset = pd.Series(self._offset(f), index=future_rows)
        log_wide = log_sales_wide(frame)
        features = self._with_base(build_features(frame, log_wide, self.spec).loc[future_rows], offset)
        added = offset if self._residual else offset * 0.0

        if self.strategy == "direct":
            horizon = (f["date"].max() - self.context_["date"].max()).days
            if horizon > self.spec.min_lag:
                raise ValueError(f"direct strategy supports h <= {self.spec.min_lag}, got {horizon}")
            log_pred = pd.Series(self.model_.predict(features[self.features_]), index=future_rows) + added
        else:
            log_pred = self._predict_recursive(frame, features, log_wide, added)

        out = pd.Series(np.expm1(log_pred.values), index=f.index, name="yhat")
        return out.reindex(future.index)

    def _predict_recursive(
        self, frame: pd.DataFrame, static: pd.DataFrame, log_wide: pd.DataFrame, offset: pd.Series
    ) -> pd.Series:
        """``static`` holds row/promo/base features for future rows; lags are rebuilt each day."""
        log_pred = pd.Series(np.nan, index=static.index)
        lag_cols = [c for c in self.features_ if c.startswith(("lag_", "roll_", "dow_"))]
        for date, rows in frame.loc[static.index].groupby("date"):
            window = log_wide.loc[:date].iloc[-(CONTEXT_DAYS + 1):]
            lagged = lag_features(window, self.spec).loc[date]
            keys = pd.MultiIndex.from_arrays([rows["store_nbr"].values, rows["family"].values])
            X = static.loc[rows.index].copy()
            X[lag_cols] = lagged.reindex(keys)[lag_cols].values
            pred = self.model_.predict(X[self.features_]) + offset.loc[rows.index].values
            log_pred.loc[rows.index] = pred
            # Feed the prediction back as the "actual" for later lags; closed days stay NaN.
            open_day = rows["is_closed"].values == 0
            log_wide.loc[date, list(zip(rows["store_nbr"], rows["family"]))] = np.where(open_day, pred, np.nan)
        return log_pred

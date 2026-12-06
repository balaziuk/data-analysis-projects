"""Baseline forecasters: naive, seasonal naive and moving average.

All of them look only at valid history (open days with a recorded value), so a
recording gap or Dec 25 right before the cutoff does not become the forecast.
"""
from __future__ import annotations

import pandas as pd

from .evaluate import SERIES


def valid_history(history: pd.DataFrame) -> pd.DataFrame:
    return history[(history["is_closed"] == 0) & (history["is_missing"] == 0)].sort_values("date")


class Naive:
    """Last observed value, repeated over the whole horizon."""

    name = "naive"

    def fit(self, history: pd.DataFrame) -> "Naive":
        self.level_ = valid_history(history).groupby(SERIES)["sales"].last().rename("yhat")
        return self

    def predict(self, future: pd.DataFrame) -> pd.Series:
        return future.join(self.level_, on=SERIES)["yhat"]


class SeasonalNaive:
    """Same weekday from the last ``n_weeks`` weeks (mean). ``n_weeks=1`` is classic lag-7."""

    def __init__(self, n_weeks: int = 1):
        self.n_weeks = n_weeks
        self.name = "seasonal_naive" if n_weeks == 1 else f"seasonal_mean_{n_weeks}w"

    def fit(self, history: pd.DataFrame) -> "SeasonalNaive":
        h = valid_history(history).assign(dow=lambda d: d["date"].dt.day_of_week)
        self.profile_ = (
            h.groupby([*SERIES, "dow"])["sales"]
            .apply(lambda s: s.tail(self.n_weeks).mean())
            .rename("yhat")
        )
        return self

    def predict(self, future: pd.DataFrame) -> pd.Series:
        f = future.assign(dow=future["date"].dt.day_of_week)
        return f.join(self.profile_, on=[*SERIES, "dow"])["yhat"]


class MovingAverage:
    """Mean of the valid days within the last ``window`` calendar days."""

    def __init__(self, window: int = 28):
        self.window = window
        self.name = f"moving_average_{window}"

    def fit(self, history: pd.DataFrame) -> "MovingAverage":
        h = valid_history(history)
        recent = h[h["date"] > h["date"].max() - pd.Timedelta(days=self.window)]
        self.level_ = recent.groupby(SERIES)["sales"].mean().rename("yhat")
        return self

    def predict(self, future: pd.DataFrame) -> pd.Series:
        return future.join(self.level_, on=SERIES)["yhat"]

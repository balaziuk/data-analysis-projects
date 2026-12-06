"""Mean of several forecasters; Prophet + LightGBM is the best model in the backtest."""
from __future__ import annotations

from typing import Callable, Sequence

import pandas as pd

from .lgbm_model import LightGBMForecaster
from .prophet_model import ProphetForecaster


def point_forecast(pred: pd.Series | pd.DataFrame) -> pd.Series:
    return pred["yhat"] if isinstance(pred, pd.DataFrame) else pred


class MeanEnsemble:
    def __init__(
        self,
        name: str = "ensemble_mean",
        members: Sequence[Callable[[], object]] = (ProphetForecaster, LightGBMForecaster),
    ):
        self.name = name
        self.members = tuple(members)

    def fit(self, history: pd.DataFrame) -> "MeanEnsemble":
        self.members_ = [make().fit(history) for make in self.members]
        return self

    def predict(self, future: pd.DataFrame) -> pd.Series:
        preds = [point_forecast(m.predict(future)).clip(lower=0) for m in self.members_]
        return (sum(preds) / len(preds)).rename("yhat")

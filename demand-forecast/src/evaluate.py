"""Metrics and rolling-origin backtesting shared by all models.

Every model implements ``fit(history) -> self`` and ``predict(future) -> Series``,
where ``history`` holds all rows up to the fold cutoff and ``future`` holds the next
``HORIZON`` days *without* the ``sales`` column, so a model cannot peek at the target.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

from .data import PROJECT_DIR
from .features import SERIES

TRAIN_START = pd.Timestamp("2015-06-01")  # after the last PRODUCE recording gap
HORIZON = 28
N_FOLDS = 12  # 12 x 28 days = Sep 2016 .. Aug 2017, includes the December peak
BACKTEST_DIR = PROJECT_DIR / "models" / "backtest"


class Forecaster(Protocol):
    name: str

    def fit(self, history: pd.DataFrame) -> "Forecaster": ...

    def predict(self, future: pd.DataFrame) -> pd.Series | pd.DataFrame:
        """A Series of point forecasts, or a frame with ``yhat`` and optionally
        ``yhat_lower`` / ``yhat_upper`` (prediction interval)."""
        ...


@dataclass(frozen=True)
class Fold:
    k: int
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    """MAE and RMSE in units sold; WAPE = sum|error| / sum(actual), in percent."""
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    err = y_pred - y_true
    return {
        "mae": float(np.abs(err).mean()),
        "rmse": float(np.sqrt((err**2).mean())),
        "wape": float(100 * np.abs(err).sum() / np.abs(y_true).sum()),
    }


def backtest_folds(
    dates: pd.Series, n_splits: int = N_FOLDS, horizon: int = HORIZON
) -> list[Fold]:
    """Expanding-window folds from TimeSeriesSplit over the daily calendar."""
    days = pd.DatetimeIndex(np.sort(dates.unique()))
    days = days[days >= TRAIN_START]
    splitter = TimeSeriesSplit(n_splits=n_splits, test_size=horizon)
    return [
        Fold(k, days[train[-1]], days[test[0]], days[test[-1]])
        for k, (train, test) in enumerate(splitter.split(days))
    ]


def run_backtest(
    make_model: Callable[[], Forecaster], df: pd.DataFrame, folds: list[Fold] | None = None
) -> pd.DataFrame:
    """One row per (fold, date, series) with actual ``sales`` and forecast ``yhat``.

    Closed days are forecast as 0 (the closure calendar is known in advance).
    """
    folds = folds or backtest_folds(df["date"])
    parts = []
    for fold in folds:
        history = df[df["date"] <= fold.train_end]
        future = df[df["date"].between(fold.test_start, fold.test_end)]
        model = make_model().fit(history)
        pred = model.predict(future.drop(columns="sales"))
        pred = (pred.to_frame("yhat") if isinstance(pred, pd.Series) else pred).reindex(future.index)
        if pred["yhat"].isna().any():
            raise ValueError(f"{model.name}: {int(pred['yhat'].isna().sum())} missing forecasts in fold {fold.k}")
        open_day = future["is_closed"] == 0
        pred = pred.clip(lower=0).where(open_day, 0.0)
        parts.append(
            future[["date", *SERIES, "sales", "is_closed", "is_missing"]].assign(
                fold=fold.k, h=(future["date"] - fold.test_start).dt.days + 1, **pred
            )
        )
    return pd.concat(parts, ignore_index=True)


def scored_rows(results: pd.DataFrame) -> pd.DataFrame:
    """Rows that count towards metrics: open days with a recorded value."""
    return results[(results["is_closed"] == 0) & (results["is_missing"] == 0)]


def score(results: pd.DataFrame) -> dict[str, float]:
    """Pooled metrics over all folds plus the spread of per-fold WAPE."""
    rows = scored_rows(results)
    metrics = regression_metrics(rows["sales"], rows["yhat"])
    per_fold = rows.groupby("fold").apply(
        lambda g: regression_metrics(g["sales"], g["yhat"])["wape"], include_groups=False
    )
    metrics["wape_fold_std"] = float(per_fold.std(ddof=1))
    if {"yhat_lower", "yhat_upper"} <= set(rows.columns):
        inside = rows["sales"].between(rows["yhat_lower"], rows["yhat_upper"])
        metrics["coverage"] = float(100 * inside.mean())
    return metrics


def score_by(results: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    rows = scored_rows(results)
    return rows.groupby(by).apply(
        lambda g: pd.Series(regression_metrics(g["sales"], g["yhat"])), include_groups=False
    )


def save_backtest(name: str, results: pd.DataFrame, out_dir: Path = BACKTEST_DIR) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.parquet"
    results.to_parquet(path, index=False)
    return path


def load_backtests(out_dir: Path = BACKTEST_DIR) -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_parquet(p) for p in sorted(out_dir.glob("*.parquet"))}

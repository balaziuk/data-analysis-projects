"""Loads the artifacts written by ``python -m src.train`` once and serves forecasts from them.

Nothing is trained here: forecasters are unpickled from models/*.joblib and only
``predict`` is called on the exogenous rows in models/future.parquet.
"""
from __future__ import annotations

import json
import logging
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.forecast import apply_intervals

logger = logging.getLogger(__name__)

REQUIRED = ("history.parquet", "future.parquet", "metrics.json", "intervals.json", "manifest.json")
SUMMARY_DAYS = 28


class ArtifactsNotLoadedError(RuntimeError):
    """Raised when a request arrives before ``load()``."""


class ForecastService:
    def __init__(self, models_dir: Path):
        self.models_dir = Path(models_dir)
        self._models: dict[str, Any] = {}
        self._lock = threading.Lock()
        self._loaded = False
        self._summary: dict | None = None

    def load(self) -> None:
        """Fail fast: a container without artifacts should not report healthy."""
        missing = [f for f in REQUIRED if not (self.models_dir / f).is_file()]
        if missing:
            raise FileNotFoundError(
                f"Missing {missing} in {self.models_dir}. Run `python -m src.train` from demand-forecast/ first."
            )
        manifest = json.loads((self.models_dir / "manifest.json").read_text(encoding="utf-8"))
        self.history = pd.read_parquet(self.models_dir / "history.parquet")
        self.future = pd.read_parquet(self.models_dir / "future.parquet")
        self.metrics = json.loads((self.models_dir / "metrics.json").read_text(encoding="utf-8"))
        self.intervals = json.loads((self.models_dir / "intervals.json").read_text(encoding="utf-8"))
        self.best_model = manifest["best_model"]
        self.data_end = pd.Timestamp(manifest["data_end"])
        for name in manifest["models"]:
            self._models[name] = joblib.load(self.models_dir / f"{name}.joblib")
        self._loaded = True
        self._all_forecasts.cache_clear()
        self._summary = None
        self._all_forecasts(self.best_model)  # warm up: the dashboard uses the best model
        logger.info("Loaded %d models from %s (best: %s)", len(self._models), self.models_dir, self.best_model)

    def _require_loaded(self) -> None:
        if not self._loaded:
            raise ArtifactsNotLoadedError("Model artifacts are not loaded")

    @property
    def model_names(self) -> list[str]:
        self._require_loaded()
        return list(self._models)

    def stores(self) -> list[dict]:
        self._require_loaded()
        cols = ["store_nbr", "city", "state", "type", "cluster"]
        stores = self.history.drop_duplicates("store_nbr")[cols].sort_values("store_nbr")
        return stores.to_dict(orient="records")

    def families(self) -> list[str]:
        self._require_loaded()
        return sorted(self.history["family"].unique().tolist())

    def series_history(self, store: int, family: str, days: int | None = None) -> pd.DataFrame:
        self._require_loaded()
        h = self.history[(self.history["store_nbr"] == store) & (self.history["family"] == family)]
        if days:
            h = h[h["date"] > self.data_end - pd.Timedelta(days=days)]
        return h

    def forecast(self, store: int, family: str, horizon: int, model: str | None = None) -> pd.DataFrame:
        self._require_loaded()
        f = self._all_forecasts(model or self.best_model)
        return f[(f["store_nbr"] == store) & (f["family"] == family) & (f["h"] <= horizon)].copy()

    @lru_cache(maxsize=None)
    def _all_forecasts(self, model: str) -> pd.DataFrame:
        """28-day forecast of every series in one batch.

        None of the served models is recursive, so the first h days of this forecast are
        exactly the h-day forecast; requests just slice it.
        """
        f = self.future
        with self._lock:  # Prophet's predict mutates model state
            pred = self._models[model].predict(f)
        yhat = (pred["yhat"] if isinstance(pred, pd.DataFrame) else pred).clip(lower=0)
        yhat = yhat.where(f["is_closed"] == 0, 0.0)
        h = (f["date"] - self.data_end).dt.days
        lower, upper = apply_intervals(yhat, f["family"], h, self.intervals[model])
        return f.assign(yhat=yhat.values, lower=lower, upper=upper, h=h.values)

    def summary(self) -> dict:
        """KPIs for the dashboard: recent sales, YoY change, model quality, next-28-day forecast."""
        self._require_loaded()
        if self._summary is None:
            self._summary = self._build_summary()
        return self._summary

    def _build_summary(self) -> dict:
        h = self.history[self.history["is_closed"] == 0]
        daily = h.groupby("date")["sales"].sum()
        end = self.data_end
        last = daily[daily.index > end - pd.Timedelta(days=SUMMARY_DAYS)].sum()
        prev = daily[(daily.index > end - pd.Timedelta(days=2 * SUMMARY_DAYS))
                     & (daily.index <= end - pd.Timedelta(days=SUMMARY_DAYS))].sum()
        year_ago_end = end - pd.Timedelta(days=364)  # 52 weeks keeps weekdays aligned
        year_ago = daily[(daily.index > year_ago_end - pd.Timedelta(days=SUMMARY_DAYS))
                         & (daily.index <= year_ago_end)].sum()

        forecasts = self._all_forecasts(self.best_model)
        by_model = {m["model"]: m for m in self.metrics["models"]}
        best = by_model[self.best_model]
        baseline = by_model.get("seasonal_mean_4w", {})
        recent = daily[daily.index > end - pd.Timedelta(days=90)]
        fc_daily = forecasts.groupby("date")[["yhat", "lower", "upper"]].sum()
        return {
            "data_start": self.history["date"].min().date().isoformat(),
            "data_end": end.date().isoformat(),
            "n_stores": int(self.history["store_nbr"].nunique()),
            "n_families": int(self.history["family"].nunique()),
            "n_series": int(self.history.groupby(["store_nbr", "family"]).ngroups),
            "sales_last_28": float(last),
            "sales_prev_28": float(prev),
            "change_vs_prev_28": float(100 * (last / prev - 1)),
            "change_vs_year_ago": float(100 * (last / year_ago - 1)),
            "best_model": self.best_model,
            "best_wape": best["wape"],
            "baseline_wape": baseline.get("wape"),
            "forecast_next_28": float(fc_daily["yhat"].sum()),
            "daily": [
                {"date": d.date().isoformat(), "sales": float(v)} for d, v in recent.items()
            ],
            "forecast_daily": [
                {"date": d.date().isoformat(), "yhat": float(r.yhat), "lower": float(r.lower), "upper": float(r.upper)}
                for d, r in fc_daily.iterrows()
            ],
        }


def to_records(frame: pd.DataFrame, columns: list[str]) -> list[dict]:
    """JSON-friendly rows: ISO dates, plain floats/ints, NaN -> None."""
    out = frame[columns].copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    out = out.astype(object).where(out.notna(), None)
    return [{k: (v.item() if isinstance(v, np.generic) else v) for k, v in row.items()} for row in out.to_dict("records")]

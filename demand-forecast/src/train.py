"""Build the model comparison, calibrate intervals and fit the served models on all data.

Usage (from the ``demand-forecast`` directory, after the notebooks filled models/backtest/):
    python -m src.train

Writes to models/:
    metrics.json       comparison of every backtested model (rolling-origin, 12 x 28 days)
    intervals.json     80 % interval quantiles of log residuals per model / family / horizon
    history.parquet    the data the API serves and forecasts from
    future.parquet     exogenous rows for the next 28 days (promo plan, holidays, closures)
    <model>.joblib     fitted forecasters listed in src.forecast.SERVED_MODELS
"""
from __future__ import annotations

import argparse
import json
import platform
import time
from datetime import datetime, timezone

import joblib
import lightgbm
import numpy as np
import pandas as pd
import prophet
import sklearn

from .data import FAMILIES, PROJECT_DIR, STORES, load_promo_plan, load_raw, load_subset, store_holidays
from .evaluate import (
    HORIZON,
    N_FOLDS,
    TRAIN_START,
    backtest_folds,
    load_backtests,
    score,
    score_by,
)
from .forecast import SERVED_MODELS, calibrate_intervals, h_bucket, holdout_coverage, make_future

MODELS_DIR = PROJECT_DIR / "models"
CALIB_FOLDS = N_FOLDS // 2  # intervals are calibrated on folds 0-5 and checked on 6-11

MODEL_INFO: dict[str, dict[str, str]] = {
    "naive": {"kind": "baseline"},
    "seasonal_naive": {"kind": "baseline"},
    "seasonal_mean_4w": {"kind": "baseline"},
    "moving_average_7": {"kind": "baseline"},
    "moving_average_28": {"kind": "baseline"},
    "prophet": {"kind": "statistical"},
    "lightgbm_recursive": {"kind": "ml"},
    "lightgbm": {"kind": "ml"},
    "hybrid": {"kind": "hybrid"},
    "hybrid_feature": {"kind": "hybrid"},
    "ensemble_mean": {"kind": "hybrid"},
}


def model_metrics(name: str, results: pd.DataFrame) -> dict:
    overall = score(results)
    rows = results.assign(bucket=h_bucket(results["h"]))
    entry = {
        "model": name,
        "kind": MODEL_INFO.get(name, {}).get("kind", "other"),
        "served": name in SERVED_MODELS,
        "mae": overall["mae"],
        "rmse": overall["rmse"],
        "wape": overall["wape"],
        "wape_fold_std": overall["wape_fold_std"],
        "coverage_80": holdout_coverage(results, CALIB_FOLDS),
        "by_family": score_by(results, "family")["wape"].round(3).to_dict(),
        "by_horizon": score_by(rows, "bucket")["wape"].round(3).to_dict(),
        "by_fold": score_by(results, "fold")["wape"].round(3).tolist(),
    }
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in entry.items()}


def print_table(entries: list[dict], best: str) -> str:
    header = f"{'Model':<22}{'MAE':>9}{'RMSE':>10}{'WAPE %':>9}{'σ fold':>8}{'cov80 %':>9}"
    lines = [header, "-" * len(header)]
    for e in entries:
        star = " *" if e["model"] == best else ""
        lines.append(
            f"{e['model']:<22}{e['mae']:>9,.0f}{e['rmse']:>10,.0f}{e['wape']:>9.2f}"
            f"{e['wape_fold_std']:>8.2f}{e['coverage_80']:>9.1f}{star}"
        )
    lines.append("* = served model with the lowest WAPE (default in the API).")
    return "\n".join(lines)


def build_metrics(backtests: dict[str, pd.DataFrame], folds: list) -> dict:
    """Comparison of every backtested model; ``best_model`` = served model with the lowest WAPE."""
    missing = [m for m in SERVED_MODELS if m not in backtests]
    if missing:
        raise SystemExit(f"No backtest for {missing}: run the notebooks 02-05 first.")
    entries = sorted((model_metrics(n, r) for n, r in backtests.items()), key=lambda e: e["wape"])
    best = min((e for e in entries if e["served"]), key=lambda e: e["wape"])["model"]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "best_model": best,
        "protocol": {
            "method": "rolling-origin backtest, TimeSeriesSplit over days, expanding window",
            "train_start": TRAIN_START.date().isoformat(),
            "n_folds": len(folds),
            "horizon_days": HORIZON,
            "test_start": folds[0].test_start.date().isoformat(),
            "test_end": folds[-1].test_end.date().isoformat(),
            "n_series": len(STORES) * len(FAMILIES),
            "stores": STORES,
            "families": FAMILIES,
            "scored_rows": "open days without recording gaps",
            "wape": "sum |error| / sum actual, %",
            "coverage_80": f"share of actuals inside the 80 % interval; calibrated on folds 0-{CALIB_FOLDS - 1}, "
                           f"measured on folds {CALIB_FOLDS}-{len(folds) - 1}",
        },
        "folds": [{"k": f.k, "test_start": f.test_start.date().isoformat(), "test_end": f.test_end.date().isoformat()}
                  for f in folds],
        "models": entries,
    }


def write_metrics(backtests: dict[str, pd.DataFrame], folds: list) -> dict:
    """Writes models/metrics.json and models/intervals.json; returns the metrics."""
    metrics = build_metrics(backtests, folds)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (MODELS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    intervals = {name: calibrate_intervals(backtests[name]) for name in SERVED_MODELS}
    (MODELS_DIR / "intervals.json").write_text(json.dumps(intervals, indent=2), encoding="utf-8")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skip-fit", action="store_true", help="only rebuild metrics.json / intervals.json")
    args = parser.parse_args()

    df = load_subset()
    metrics = write_metrics(load_backtests(), backtest_folds(df["date"]))
    print(print_table(metrics["models"], metrics["best_model"]) + "\n")
    print(f"Saved metrics.json and intervals.json -> {MODELS_DIR}")
    if args.skip_fit:
        return
    best = metrics["best_model"]

    raw = load_raw()
    stores = raw["stores"][raw["stores"]["store_nbr"].isin(STORES)]
    future = make_future(df, store_holidays(raw["holidays"], stores), load_promo_plan())
    df.to_parquet(MODELS_DIR / "history.parquet", index=False)
    future.to_parquet(MODELS_DIR / "future.parquet", index=False)
    print(f"Future: {future['date'].min().date()} .. {future['date'].max().date()}, "
          f"promo plan for {future['promo_source'].eq('plan').mean():.0%} of rows")

    for name, make in SERVED_MODELS.items():
        start = time.perf_counter()
        model = make().fit(df)
        path = MODELS_DIR / f"{name}.joblib"
        joblib.dump(model, path, compress=3)
        print(f"  {name:<20} fitted in {time.perf_counter() - start:5.1f}s -> {path.name} "
              f"({path.stat().st_size / 1024:,.0f} KiB)")

    manifest = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "data_end": df["date"].max().date().isoformat(),
        "models": list(SERVED_MODELS),
        "best_model": best,
        "versions": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "lightgbm": lightgbm.__version__,
            "prophet": prophet.__version__,
        },
    }
    (MODELS_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Saved manifest.json")


if __name__ == "__main__":
    main()

"""Train, compare and persist the EstateAI price model.

Usage (from the ``backend`` directory):
    python -m ml.train
    python -m ml.train --data data/train.csv --output models/house_price_pipeline.joblib
"""
from __future__ import annotations

import argparse
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import lightgbm
import numpy as np
import pandas as pd
import sklearn
import xgboost
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor

from .evaluate import cross_validate_pipeline, feature_importances, regression_metrics
from .features import NEIGHBORHOODS, KITCHEN_QUALITIES, TARGET, USER_FEATURES
from .preprocessing import build_pipeline

BACKEND_DIR = Path(__file__).resolve().parents[1]
RANDOM_STATE = 42
TEST_SIZE = 0.2


def make_models() -> dict[str, object]:
    return {
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=500, min_samples_leaf=2, max_features=0.5,
            random_state=RANDOM_STATE, n_jobs=-1,
        ),
        "XGBoostRegressor": XGBRegressor(
            n_estimators=600, learning_rate=0.03, max_depth=3, subsample=0.8,
            colsample_bytree=0.8, min_child_weight=2, tree_method="hist",
            random_state=RANDOM_STATE, n_jobs=-1,
        ),
        "LGBMRegressor": LGBMRegressor(
            n_estimators=600, learning_rate=0.03, num_leaves=15, min_child_samples=10,
            subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
            importance_type="gain", random_state=RANDOM_STATE, n_jobs=-1, verbose=-1,
        ),
    }


def load_data(path: Path) -> tuple[pd.DataFrame, pd.Series]:
    df = pd.read_csv(path)
    needed = USER_FEATURES + ["YrSold", TARGET]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise SystemExit(f"{path} is missing required columns: {missing}")
    unknown_hoods = set(df["Neighborhood"].dropna()) - set(NEIGHBORHOODS)
    unknown_kitchen = set(df["KitchenQual"].dropna()) - set(KITCHEN_QUALITIES)
    if unknown_hoods or unknown_kitchen:
        raise SystemExit(f"Categories not covered by API schema: {unknown_hoods | unknown_kitchen}")
    df = df.dropna(subset=[TARGET])
    # YrSold is only used to compute age features during training.
    return df[USER_FEATURES + ["YrSold"]].copy(), df[TARGET].astype(float)


def print_table(rows: list[dict], winner: str) -> str:
    header = (
        f"{'Model':<24}{'CV RMSE':>10}{'CV R2':>8}{'MAE':>10}{'RMSE':>10}{'R2':>8}{'MAPE %':>9}{'Fit s':>8}"
    )
    lines = [header, "-" * len(header)]
    for r in rows:
        star = " *" if r["model"] == winner else ""
        lines.append(
            f"{r['model']:<24}{r['cv']['mean']['rmse']:>10,.0f}{r['cv']['mean']['r2']:>8.4f}"
            f"{r['test']['mae']:>10,.0f}{r['test']['rmse']:>10,.0f}{r['test']['r2']:>8.4f}"
            f"{r['test']['mape']:>9.2f}{r['fit_seconds']:>8.1f}{star}"
        )
    lines.append("MAE / RMSE / R2 / MAPE are held-out test-split values; * = selected model (lowest CV RMSE).")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=BACKEND_DIR / "data" / "train.csv")
    parser.add_argument(
        "--output", type=Path, default=BACKEND_DIR / "models" / "house_price_pipeline.joblib"
    )
    parser.add_argument("--folds", type=int, default=5)
    args = parser.parse_args()

    X, y = load_data(args.data)
    reference_year = int(X["YrSold"].mode().iloc[0])
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )
    print(f"Rows: {len(X)} | train: {len(X_train)} | test: {len(X_test)} | reference year: {reference_year}\n")

    results, fitted = [], {}
    for name, model in make_models().items():
        pipeline = build_pipeline(model, reference_year)
        print(f"[{name}] {args.folds}-fold CV on the training split ...")
        cv = cross_validate_pipeline(pipeline, X_train, y_train, n_splits=args.folds, random_state=RANDOM_STATE)
        start = time.perf_counter()
        pipeline.fit(X_train, y_train)
        fit_seconds = time.perf_counter() - start
        test = regression_metrics(y_test, pipeline.predict(X_test))
        fitted[name] = pipeline
        results.append({"model": name, "cv": cv, "test": test, "fit_seconds": round(fit_seconds, 2)})

    winner = min(results, key=lambda r: r["cv"]["mean"]["rmse"])["model"]
    print("\n" + print_table(results, winner) + "\n")

    best = fitted[winner]
    importances = feature_importances(best)
    print(f"Top 10 feature importances ({winner}, share of total model importance):")
    for item in importances[:10]:
        print(f"  {item['label']:<46}{item['importance'] * 100:6.2f}%")

    winner_result = next(r for r in results if r["model"] == winner)
    metadata = {
        "model_name": winner,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "cv_folds": args.folds,
        "reference_year": reference_year,
        "target_transform": "log1p",
        "selection_criterion": "lowest mean cross-validated RMSE on the training split",
        "metrics": winner_result["test"],
        "cv_metrics": winner_result["cv"]["mean"],
        "comparison": [
            {"model": r["model"], "is_selected": r["model"] == winner,
             "cv": r["cv"]["mean"], **r["test"]}
            for r in results
        ],
        "feature_importances": importances,
        "versions": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "lightgbm": lightgbm.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": best, "metadata": metadata}, args.output, compress=3)
    (args.output.parent / "training_report.json").write_text(json.dumps(metadata, indent=2))
    print(f"\nSaved artifact -> {args.output} ({args.output.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()

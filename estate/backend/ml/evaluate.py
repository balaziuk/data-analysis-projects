"""Metrics, cross-validation and feature-importance helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import KFold
from sklearn.pipeline import Pipeline

from .features import CATEGORICAL_INPUTS, FEATURE_LABELS


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    """All metrics are computed on the original dollar scale. MAPE is a percentage."""
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)),
        "mape": float(mean_absolute_percentage_error(y_true, y_pred) * 100),
    }


def cross_validate_pipeline(
    pipeline: Pipeline,
    X: pd.DataFrame,  # noqa: N803
    y: pd.Series,
    n_splits: int = 5,
    random_state: int = 42,
) -> dict[str, dict[str, float]]:
    """K-fold CV; each fold refits a fresh clone so no preprocessing state leaks."""
    folds = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    rows = []
    for train_idx, val_idx in folds.split(X):
        estimator = clone(pipeline).fit(X.iloc[train_idx], y.iloc[train_idx])
        rows.append(regression_metrics(y.iloc[val_idx], estimator.predict(X.iloc[val_idx])))
    frame = pd.DataFrame(rows)
    return {"mean": frame.mean().to_dict(), "std": frame.std(ddof=1).to_dict()}


def feature_importances(pipeline: Pipeline, top_k: int | None = None) -> list[dict]:
    """Model importances normalised to sum to 1.

    One-hot columns are summed back to their source feature, so all
    ``Neighborhood_*`` columns report as a single ``Neighborhood`` entry.
    """
    names = pipeline.named_steps["preprocess"].get_feature_names_out()
    model = pipeline.named_steps["model"].regressor_
    raw = np.asarray(model.feature_importances_, dtype=float)
    total = raw.sum()
    raw = raw / total if total > 0 else raw
    grouped: dict[str, float] = {}
    for name, value in zip(names, raw):
        base = next((c for c in CATEGORICAL_INPUTS if name.startswith(f"{c}_")), name)
        grouped[base] = grouped.get(base, 0.0) + float(value)
    ranked = sorted(grouped.items(), key=lambda kv: kv[1], reverse=True)
    if top_k:
        ranked = ranked[:top_k]
    return [
        {"feature": f, "label": FEATURE_LABELS.get(f, f), "importance": round(v, 6)}
        for f, v in ranked
    ]

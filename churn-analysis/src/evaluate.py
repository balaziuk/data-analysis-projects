"""Metrics shared by all models, plus cross-validation on the train part.

Accuracy is reported only to show why it misleads here: with 26.5 % churn a model that
never predicts churn already gets 73.5 %. ROC-AUC and PR-AUC judge the ranking of
customers by risk and do not depend on a threshold; precision, recall and F1 describe
the decisions at a chosen threshold.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    make_scorer,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.metrics import precision_recall_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate

from .preprocessing import RANDOM_STATE

N_FOLDS = 5
HIGH_RISK = 0.7  # the "high risk" level from the course guide

# zero_division=0: a model that never predicts churn has undefined precision, count it as 0.
CV_SCORING = {
    "roc_auc": "roc_auc",
    "pr_auc": "average_precision",
    "precision": make_scorer(precision_score, zero_division=0),
    "recall": make_scorer(recall_score, zero_division=0),
    "f1": make_scorer(f1_score, zero_division=0),
    "accuracy": "accuracy",
}


def make_cv(random_state: int = RANDOM_STATE) -> StratifiedKFold:
    """The same folds for every model, so their scores are directly comparable."""
    return StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=random_state)


def classification_metrics(y_true, proba, threshold: float = 0.5) -> dict[str, float]:
    """All metrics for predicted churn probabilities at a given classification threshold."""
    y_true = np.asarray(y_true)
    y_pred = (np.asarray(proba) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "threshold": threshold,
        "roc_auc": roc_auc_score(y_true, proba),
        "pr_auc": average_precision_score(y_true, proba),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "accuracy": accuracy_score(y_true, y_pred),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def out_of_fold_proba(model, X: pd.DataFrame, y: pd.Series, random_state: int = RANDOM_STATE) -> np.ndarray:
    """Churn probability for every row, predicted by a model trained without that row."""
    return cross_val_predict(model, X, y, cv=make_cv(random_state), method="predict_proba", n_jobs=-1)[:, 1]


def precision_at_recall(y_true, proba, target_recall: float) -> float:
    """The best precision reachable by moving the threshold while keeping recall >= target.

    This compares models at the same share of found churners, so a model does not look
    better just because its probabilities are shifted and 0.5 falls in a different place.
    """
    precision, recall, _ = precision_recall_curve(y_true, proba)
    return float(precision[recall >= target_recall].max())


def find_threshold(y_true, proba, min_precision: float) -> float:
    """The threshold with the highest recall among those with precision >= ``min_precision``.

    Must be called on out-of-fold train predictions: choosing it on the test part would
    make the test result look better than it will be on new customers.
    """
    precision, recall, thresholds = precision_recall_curve(y_true, proba)
    allowed = np.flatnonzero(precision[:-1] >= min_precision)  # the last curve point has no threshold
    if allowed.size == 0:
        raise ValueError(f"No threshold reaches precision {min_precision}")
    return float(thresholds[allowed[np.argmax(recall[allowed])]])


def risk_level(proba: float, threshold: float, high_risk: float = HIGH_RISK) -> str:
    """low: not worth contacting; medium: above the business threshold; high: very likely to leave."""
    if proba >= max(threshold, high_risk):
        return "high"
    return "medium" if proba >= threshold else "low"


def threshold_table(y_true, proba, thresholds=None) -> list[dict]:
    """What each threshold would mean for the business: who gets flagged and who gets missed."""
    thresholds = np.arange(0.1, 0.75, 0.05) if thresholds is None else thresholds
    rows = []
    for threshold in thresholds:
        m = classification_metrics(y_true, proba, float(threshold))
        rows.append({
            "threshold": round(float(threshold), 2),
            "precision": m["precision"],
            "recall": m["recall"],
            "f1": m["f1"],
            "flagged_share": float((np.asarray(proba) >= threshold).mean()),
        })
    return rows


def risk_table(y_true, proba, threshold: float) -> list[dict]:
    """Size of each risk level and the share of customers in it who really left."""
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    levels = np.array([risk_level(p, threshold) for p in proba])
    rows = []
    for level in ["low", "medium", "high"]:
        mask = levels == level
        rows.append({
            "level": level,
            "customers": int(mask.sum()),
            "share": float(mask.mean()),
            "mean_probability": float(proba[mask].mean()) if mask.any() else None,
            "actual_churn": float(y_true[mask].mean()) if mask.any() else None,
        })
    return rows


def calibration_table(y_true, proba, n_bins: int = 10) -> list[dict]:
    """Equal-sized groups by predicted probability: does "30 %" really mean 30 % leave?"""
    frame = pd.DataFrame({"y": np.asarray(y_true), "p": np.asarray(proba)})
    frame["bin"] = pd.qcut(frame["p"], q=n_bins, duplicates="drop")
    grouped = frame.groupby("bin", observed=True).agg(predicted=("p", "mean"), actual=("y", "mean"), customers=("y", "size"))
    return grouped.reset_index(drop=True).to_dict("records")


def bootstrap_ci(y_true, proba, threshold: float, n_boot: int = 1000, seed: int = RANDOM_STATE) -> dict[str, list[float]]:
    """95 % confidence intervals: resample the test customers and recompute the metrics.

    The test part is one finite sample of 1409 customers, so its metrics are estimates too.
    """
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    rng = np.random.default_rng(seed)
    names = ["roc_auc", "pr_auc", "precision", "recall", "f1"]
    samples = {name: [] for name in names}
    for _ in range(n_boot):
        idx = rng.integers(0, len(y_true), len(y_true))
        m = classification_metrics(y_true[idx], proba[idx], threshold)
        for name in names:
            samples[name].append(m[name])
    return {name: [float(v) for v in np.percentile(samples[name], [2.5, 97.5])] for name in names}


def curve_points(y_true, proba, n_points: int = 51) -> dict[str, dict[str, list[float]]]:
    """ROC and PR curves on a fixed grid: small enough for metrics.json and the web page."""
    grid = np.linspace(0, 1, n_points)
    fpr, tpr, _ = roc_curve(y_true, proba)
    precision, recall, _ = precision_recall_curve(y_true, proba)
    # recall decreases along the PR curve, np.interp needs increasing x values.
    return {
        "roc": {"fpr": grid.tolist(), "tpr": np.interp(grid, fpr, tpr).tolist()},
        "pr": {"recall": grid.tolist(), "precision": np.interp(grid, recall[::-1], precision[::-1]).tolist()},
    }


def build_dashboard(customers: pd.DataFrame, churned, proba, threshold: float, n_bins: int = 20) -> dict:
    """Aggregates for the web dashboard, computed once because the API has no raw data.

    ``proba`` must come from models that did not train on these customers. Potential loss
    is an expected value: each customer's monthly bill weighted by their churn probability.
    """
    proba = np.asarray(proba)
    charges = customers["MonthlyCharges"].to_numpy()
    levels = np.array([risk_level(p, threshold) for p in proba])
    counts, edges = np.histogram(proba, bins=n_bins, range=(0, 1))
    return {
        "customers": len(customers),
        "churn_rate": float(np.mean(churned)),
        "avg_tenure": float(customers["tenure"].mean()),
        "risk_levels": {level: int((levels == level).sum()) for level in ["low", "medium", "high"]},
        "potential_monthly_loss": float((proba * charges).sum()),
        "high_risk_monthly_revenue": float(charges[levels == "high"].sum()),
        "threshold": threshold,
        "probability_histogram": [
            {"from": float(edges[i]), "to": float(edges[i + 1]), "customers": int(counts[i])} for i in range(n_bins)
        ],
    }


def cv_summary(models: dict, X: pd.DataFrame, y: pd.Series, random_state: int = RANDOM_STATE) -> pd.DataFrame:
    """Mean and std of every metric per model over the CV folds.

    Each model is a whole Pipeline, so the preprocessor is refitted on the training
    folds of each split and never sees the fold it is scored on. A different
    ``random_state`` gives new folds, which is how a hyperparameter search result is
    re-checked on splits it was not selected on.
    """
    rows = {}
    for name, model in models.items():
        scores = cross_validate(model, X, y, cv=make_cv(random_state), scoring=CV_SCORING, n_jobs=-1)
        row = {}
        for metric in CV_SCORING:
            row[metric] = scores[f"test_{metric}"].mean()
            row[f"{metric}_std"] = scores[f"test_{metric}"].std()
        rows[name] = row
    return pd.DataFrame(rows).T.rename_axis("model")

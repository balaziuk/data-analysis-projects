"""Metrics on small hand-checked examples."""
import numpy as np
import pytest

from src.evaluate import (
    bootstrap_ci,
    calibration_table,
    classification_metrics,
    curve_points,
    find_threshold,
    make_cv,
    precision_at_recall,
    risk_level,
    risk_table,
)


def test_find_threshold_takes_highest_recall_with_enough_precision():
    y_true = [1, 1, 0, 1, 0, 0]
    proba = [0.9, 0.8, 0.7, 0.6, 0.5, 0.1]
    # Down to 0.6 precision is 3/4 and recall 1.0; nothing lower adds recall.
    assert find_threshold(y_true, proba, min_precision=0.7) == pytest.approx(0.6)
    # With a strict limit only the two top customers qualify.
    assert find_threshold(y_true, proba, min_precision=0.9) == pytest.approx(0.8)


def test_find_threshold_fails_clearly_when_precision_is_out_of_reach():
    with pytest.raises(ValueError):
        find_threshold([0, 1], [0.9, 0.1], min_precision=0.9)


@pytest.mark.parametrize(
    "proba, expected",
    [(0.1, "low"), (0.3, "medium"), (0.69, "medium"), (0.7, "high"), (0.95, "high")],
)
def test_risk_levels(proba, expected):
    assert risk_level(proba, threshold=0.25, high_risk=0.7) == expected


def test_risk_level_stays_ordered_if_threshold_is_above_high_risk():
    assert risk_level(0.75, threshold=0.8, high_risk=0.7) == "low"
    assert risk_level(0.85, threshold=0.8, high_risk=0.7) == "high"


def test_risk_table_counts_every_customer_once():
    rows = risk_table([0, 0, 1, 1], [0.1, 0.3, 0.3, 0.9], threshold=0.25)
    assert [r["customers"] for r in rows] == [1, 2, 1]
    assert rows[1]["actual_churn"] == pytest.approx(0.5)


def test_calibration_table_covers_all_customers():
    y = np.array([0, 1] * 50)
    proba = np.linspace(0.01, 0.99, 100)
    rows = calibration_table(y, proba, n_bins=10)
    assert len(rows) == 10
    assert sum(r["customers"] for r in rows) == 100


def test_bootstrap_interval_contains_the_point_estimate():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 400)
    proba = np.clip(y * 0.4 + rng.random(400) * 0.6, 0, 1)
    low, high = bootstrap_ci(y, proba, 0.5, n_boot=200)["roc_auc"]
    assert low < classification_metrics(y, proba)["roc_auc"] < high


def test_curve_points_are_on_a_fixed_grid_and_end_correctly():
    curves = curve_points([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8], n_points=11)
    assert len(curves["roc"]["fpr"]) == len(curves["roc"]["tpr"]) == 11
    assert curves["roc"]["tpr"][-1] == 1.0
    assert len(curves["pr"]["recall"]) == len(curves["pr"]["precision"]) == 11


def test_precision_at_recall_uses_the_best_allowed_threshold():
    y_true = [1, 1, 0, 0]
    proba = [0.9, 0.5, 0.6, 0.1]
    # Recall 0.5 needs only the top customer (precision 1.0); recall 1.0 also takes in one false alarm.
    assert precision_at_recall(y_true, proba, 0.5) == pytest.approx(1.0)
    assert precision_at_recall(y_true, proba, 1.0) == pytest.approx(2 / 3)


def test_metrics_at_threshold_match_a_hand_count():
    y_true = [1, 1, 0, 0]
    proba = [0.9, 0.2, 0.6, 0.1]
    m = classification_metrics(y_true, proba, threshold=0.5)
    assert (m["tp"], m["fn"], m["fp"], m["tn"]) == (1, 1, 1, 1)
    assert m["precision"] == pytest.approx(0.5)
    assert m["recall"] == pytest.approx(0.5)
    assert m["f1"] == pytest.approx(0.5)


def test_lower_threshold_raises_recall():
    y_true = [1, 1, 0, 0]
    proba = [0.9, 0.2, 0.6, 0.1]
    assert classification_metrics(y_true, proba, threshold=0.15)["recall"] == 1.0


def test_model_that_never_predicts_churn_has_zero_recall_and_precision():
    m = classification_metrics([1, 0, 0, 0], [0.1, 0.1, 0.1, 0.1], threshold=0.5)
    assert m["recall"] == 0
    assert m["precision"] == 0
    assert m["accuracy"] == 0.75


def test_folds_are_stratified_and_reproducible():
    y = np.array([1] * 25 + [0] * 75)
    X = np.zeros((100, 1))
    folds = list(make_cv().split(X, y))
    assert all(y[test].mean() == pytest.approx(0.25) for _, test in folds)
    assert all(np.array_equal(a[1], b[1]) for a, b in zip(folds, make_cv().split(X, y)))

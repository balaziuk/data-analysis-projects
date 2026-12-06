"""The search spaces are valid and tuned parameters survive saving and loading."""
import json

import joblib
import pytest

from src.preprocessing import RAW_CSV, clean, load_raw, split_data
from sklearn.dummy import DummyClassifier

from src.train import (
    PARAM_DISTRIBUTIONS,
    build_imbalance_variants,
    build_smote_pipeline,
    build_tree_models,
    build_tuned_models,
    evaluate_candidates,
    load_tuning,
    save_artifacts,
    save_tuning,
    tune,
)

needs_data = pytest.mark.skipif(not RAW_CSV.exists(), reason="dataset is not in data/raw/")


@pytest.fixture(scope="module")
def small_train():
    X_train, _, y_train, _ = split_data(clean(load_raw()))
    return X_train.head(600), y_train.head(600)


def test_every_model_has_a_search_space():
    assert set(build_tree_models()) == set(PARAM_DISTRIBUTIONS)


@needs_data
@pytest.mark.parametrize("name", list(PARAM_DISTRIBUTIONS))
def test_search_runs_and_predicts_probabilities(name, small_train):
    X, y = small_train
    search = tune(name, X, y, n_iter=2, n_jobs=1)
    proba = search.predict_proba(X.head(5))[:, 1]
    assert ((proba >= 0) & (proba <= 1)).all()


@needs_data
def test_smote_changes_training_data_only(small_train):
    X, y = small_train
    # A "prior" dummy just memorises class shares, which shows what the classifier was trained on.
    pipeline = build_smote_pipeline(DummyClassifier(strategy="prior")).fit(X, y)
    assert y.mean() < 0.4
    assert pipeline.named_steps["model"].class_prior_[1] == pytest.approx(0.5)
    # Prediction does not resample: one output row for each input row.
    assert len(pipeline.predict_proba(X)) == len(X)


@needs_data
def test_imbalance_variants_set_the_expected_options(small_train):
    _, y = small_train
    params = {
        "xgboost": {"model__max_depth": 2},
        "lightgbm": {"model__num_leaves": 3},
        "random_forest": {"model__max_depth": 2},
    }
    variants = build_imbalance_variants(y, params)
    assert len(variants) == 12
    ratio = (y == 0).sum() / (y == 1).sum()
    assert variants["xgboost / weights"].get_params()["model__scale_pos_weight"] == pytest.approx(ratio)
    assert variants["lightgbm / weights"].get_params()["model__class_weight"] == "balanced"
    assert variants["lightgbm / none"].get_params()["model__class_weight"] is None
    assert "smote" in variants["random_forest / smote"].named_steps


FAST_PARAMS = {
    "xgboost": {"model__n_estimators": 20, "model__max_depth": 2},
    "lightgbm": {"model__n_estimators": 20, "model__num_leaves": 4},
    "random_forest": {"model__n_estimators": 20, "model__max_depth": 3},
}


@needs_data
def test_choices_do_not_depend_on_test_labels(small_train):
    """The model and the threshold must come out the same whatever y_test contains."""
    X, y = small_train
    X_tr, X_te, y_tr, y_te = X.iloc[:450], X.iloc[450:], y.iloc[:450], y.iloc[450:]
    first = evaluate_candidates(X_tr, y_tr, X_te, y_te, FAST_PARAMS, min_precision=0.4).report
    second = evaluate_candidates(X_tr, y_tr, X_te, 1 - y_te, FAST_PARAMS, min_precision=0.4).report
    assert first["best_model"] == second["best_model"]
    assert first["threshold"] == second["threshold"]
    assert not first["best_model"].startswith("dummy")


@needs_data
def test_artifacts_can_be_saved_and_loaded(small_train, tmp_path):
    X, y = small_train
    X_tr, X_te, y_tr, y_te = X.iloc[:450], X.iloc[450:], y.iloc[:450], y.iloc[450:]
    result = evaluate_candidates(X_tr, y_tr, X_te, y_te, FAST_PARAMS, min_precision=0.4)
    model_path, metrics_path = tmp_path / "model.joblib", tmp_path / "metrics.json"
    save_artifacts(result, model_path, metrics_path)

    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert report["best_model"] == result.report["best_model"]
    assert len(report["models"]) == 6
    loaded = joblib.load(model_path).predict_proba(X_te)[:, 1]
    assert loaded == pytest.approx(result.test_proba[report["best_model"]])


def test_tuned_params_round_trip_through_json(tmp_path):
    path = tmp_path / "tuning.json"
    params = {"lightgbm": {"model__num_leaves": 7, "model__learning_rate": 0.05}}
    save_tuning(params, path)
    assert load_tuning(path) == params
    model = build_tuned_models(load_tuning(path))["lightgbm"]
    assert model.get_params()["model__num_leaves"] == 7

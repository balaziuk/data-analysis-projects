"""SHAP values must add up to the model output, also after grouping by original feature."""
import json

import numpy as np
import pytest

from src.explain import ChurnExplainer, global_importance, original_feature, save_feature_importance
from src.preprocessing import FEATURES, RAW_CSV, clean, load_raw, split_data
from src.train import build_tree_models

pytestmark = pytest.mark.skipif(not RAW_CSV.exists(), reason="dataset is not in data/raw/")


@pytest.fixture(scope="module")
def fitted():
    X_train, X_test, y_train, y_test = split_data(clean(load_raw()))
    model = build_tree_models()["xgboost"].set_params(model__n_estimators=30, model__max_depth=3)
    model.fit(X_train, y_train)
    return model, ChurnExplainer(model), X_test.head(100), y_test.head(100)


def log_odds(p):
    return np.log(p / (1 - p))


def test_grouped_shap_adds_up_to_the_model_output(fitted):
    model, explainer, X, _ = fitted
    grouped = explainer.feature_values(X)
    expected = log_odds(model.predict_proba(X)[:, 1])
    assert explainer.base_value + grouped.sum(axis=1).to_numpy() == pytest.approx(expected, abs=1e-3)


def test_every_original_feature_gets_one_column(fitted):
    _, explainer, X, _ = fitted
    assert list(explainer.feature_values(X).columns) == FEATURES


@pytest.mark.parametrize(
    "encoded, expected",
    [("tenure", "tenure"), ("Contract_Two year", "Contract"), ("OnlineSecurity_No internet service", "OnlineSecurity")],
)
def test_original_feature(encoded, expected):
    assert original_feature(encoded) == expected


def test_unknown_encoded_name_is_an_error():
    with pytest.raises(ValueError):
        original_feature("nonsense")


def test_top_factors_are_sorted_with_correct_direction(fitted):
    _, explainer, X, _ = fitted
    factors = explainer.top_factors(X.head(1), n=5)
    strengths = [abs(f["shap"]) for f in factors]
    assert len(factors) == 5
    assert strengths == sorted(strengths, reverse=True)
    for factor in factors:
        assert (factor["direction"] == "increases") == (factor["shap"] > 0)
        assert factor["value"] == X[factor["feature"]].iloc[0]
    json.dumps(factors)  # must be JSON-serialisable for the API


def test_global_importance_covers_all_features_and_saves(fitted, tmp_path):
    model, explainer, X, y = fitted
    table = global_importance(model, explainer, X, y)
    assert set(table.index) == set(FEATURES)
    assert table["shap"].is_monotonic_decreasing
    path = tmp_path / "importance.json"
    save_feature_importance(table, path)
    records = json.loads(path.read_text(encoding="utf-8"))
    assert records[0]["feature"] == table.index[0]
    assert set(records[0]) == {"feature", "shap", "gain", "permutation", "permutation_std"}

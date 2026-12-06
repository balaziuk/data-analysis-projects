"""Data cleaning, the stratified split and the absence of data leakage in preprocessing."""
import numpy as np
import pandas as pd
import pytest

from src.preprocessing import (
    FEATURES,
    ID_COLUMN,
    NUMERIC_FEATURES,
    RAW_CSV,
    TARGET,
    build_preprocessor,
    clean,
    load_raw,
    split_data,
)

pytestmark = pytest.mark.skipif(not RAW_CSV.exists(), reason="dataset is not in data/raw/")


@pytest.fixture(scope="module")
def data() -> pd.DataFrame:
    return clean(load_raw())


@pytest.fixture(scope="module")
def split(data):
    return split_data(data)


def test_clean_turns_blank_total_charges_into_zero_for_new_customers():
    raw = pd.DataFrame({"tenure": [0, 5], "TotalCharges": [" ", "100.5"]})
    assert clean(raw)["TotalCharges"].tolist() == [0.0, 100.5]


def test_clean_keeps_nan_when_tenure_is_positive():
    raw = pd.DataFrame({"tenure": [5], "TotalCharges": [" "]})
    assert clean(raw)["TotalCharges"].isna().all()


def test_clean_does_not_change_its_input():
    raw = pd.DataFrame({"tenure": [0], "TotalCharges": [" "]})
    clean(raw)
    assert raw["TotalCharges"].iloc[0] == " "


def test_id_and_target_are_not_features(split):
    X_train, X_test, _, _ = split
    for X in (X_train, X_test):
        assert ID_COLUMN not in X.columns and TARGET not in X.columns
        assert list(X.columns) == FEATURES


def test_split_is_stratified_and_has_no_shared_customers(split):
    X_train, X_test, y_train, y_test = split
    assert abs(y_train.mean() - y_test.mean()) < 0.001
    assert X_train.index.intersection(X_test.index).empty


def test_split_is_reproducible(data, split):
    assert split_data(data)[0].index.equals(split[0].index)


def test_scaler_is_learned_from_train_only(split):
    X_train, _, _, _ = split
    scaler = build_preprocessor().fit(X_train).named_transformers_["num"].named_steps["scale"]
    assert scaler.mean_ == pytest.approx(X_train[NUMERIC_FEATURES].mean().to_numpy())


def test_test_rows_do_not_influence_the_fitted_preprocessor(split):
    X_train, X_test, _, _ = split
    probe = X_test.head(50)
    expected = build_preprocessor().fit(X_train).transform(probe)

    # Fitting again on the same train rows gives the same output whatever the test rows hold,
    # while fitting on train + distorted test rows does change it. This shows that the first
    # result depends on train alone and that the check can detect leakage.
    assert np.array_equal(build_preprocessor().fit(X_train).transform(probe), expected)
    distorted = X_test.assign(MonthlyCharges=X_test["MonthlyCharges"] * 100)
    leaky = build_preprocessor().fit(pd.concat([X_train, distorted])).transform(probe)
    assert not np.array_equal(leaky, expected)


def test_output_has_no_nan_and_one_name_per_column(split):
    X_train, X_test, _, _ = split
    preprocessor = build_preprocessor().fit(X_train)
    output = preprocessor.transform(X_test)
    assert not np.isnan(output).any()
    assert output.shape[1] == len(preprocessor.get_feature_names_out())


def test_unseen_category_and_missing_number_do_not_crash(split):
    X_train, X_test, _, _ = split
    preprocessor = build_preprocessor().fit(X_train)
    row = X_test.head(1).copy()
    row["Contract"] = "Three year"
    row["TotalCharges"] = np.nan
    output = preprocessor.transform(row)
    assert not np.isnan(output).any()

    names = list(preprocessor.get_feature_names_out())
    contract = [i for i, name in enumerate(names) if name.startswith("Contract_")]
    assert output[0, contract].sum() == 0


def test_scaling_is_optional_for_trees(split):
    X_train, X_test, _, _ = split
    preprocessor = build_preprocessor(scale_numeric=False).fit(X_train)
    names = list(preprocessor.get_feature_names_out())
    output = preprocessor.transform(X_test)
    assert output[:, names.index("tenure")] == pytest.approx(X_test["tenure"].to_numpy())

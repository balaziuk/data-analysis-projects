"""Leakage and train/serve parity checks for the feature pipeline and forecasters."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data import load_subset
from src.evaluate import backtest_folds
from src.features import LAG_SPECS, build_features, lag_features, log_sales_wide
from src.lgbm_model import LightGBMForecaster


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    return load_subset()


@pytest.fixture(scope="module")
def log_wide(df) -> pd.DataFrame:
    return log_sales_wide(df)


@pytest.mark.parametrize("strategy", ["recursive", "direct"])
def test_lag_features_ignore_values_from_the_last_min_lag_days(log_wide, strategy):
    """Features at date t must not change when values at t - min_lag + 1 .. end change."""
    spec = LAG_SPECS[strategy]
    t = pd.Timestamp("2017-03-01")
    original = lag_features(log_wide, spec).loc[t]
    perturbed = log_wide.copy()
    perturbed.loc[t - pd.Timedelta(days=spec.min_lag - 1):] = 99.0
    after = lag_features(perturbed, spec).loc[t]
    pd.testing.assert_frame_equal(original, after)


def test_direct_spec_covers_full_horizon():
    assert LAG_SPECS["direct"].min_lag >= 28


def test_features_align_with_rows(df, log_wide):
    rows = df[df["date"] == "2017-03-01"]
    X = build_features(rows, log_wide, LAG_SPECS["recursive"])
    assert X.index.equals(rows.index)
    expected = np.log1p(df.loc[(df["date"] == "2017-02-28")].set_index(["store_nbr", "family"])["sales"])
    got = pd.Series(X["lag_1"].values, index=pd.MultiIndex.from_frame(rows[["store_nbr", "family"]]))
    pd.testing.assert_series_equal(got.sort_index(), expected.sort_index(), check_names=False)


@pytest.mark.parametrize("strategy", ["recursive", "direct"])
def test_forecast_does_not_depend_on_future_actuals(df, strategy):
    fold = backtest_folds(df["date"])[-1]
    history = df[df["date"] <= fold.train_end]
    future = df[df["date"].between(fold.test_start, fold.test_end)]
    model = LightGBMForecaster(strategy=strategy, params={"n_estimators": 50}).fit(history)
    a = model.predict(future.drop(columns="sales"))
    b = model.predict(future.assign(sales=future["sales"] * 10).drop(columns="sales"))
    pd.testing.assert_series_equal(a, b)
    assert a.notna().all() and (a >= 0).all()


def test_direct_forecast_equals_features_built_with_actuals(df):
    """All direct lags are >= 28, so knowing the test window's actuals changes nothing."""
    fold = backtest_folds(df["date"])[-1]
    history = df[df["date"] <= fold.train_end]
    future = df[df["date"].between(fold.test_start, fold.test_end)]
    model = LightGBMForecaster(strategy="direct", params={"n_estimators": 50}).fit(history)
    served = model.predict(future.drop(columns="sales"))

    seen = df[df["date"] <= fold.test_end]
    X = build_features(seen, log_sales_wide(seen), LAG_SPECS["direct"]).loc[future.index, model.features_]
    with_actuals = pd.Series(np.expm1(model.model_.predict(X)), index=future.index, name="yhat")
    pd.testing.assert_series_equal(served, with_actuals, rtol=1e-9)


def test_recursive_one_step_matches_training_features(df):
    """For h = 1 the recursive path must build exactly the features used in training."""
    fold = backtest_folds(df["date"])[-1]
    history = df[df["date"] <= fold.train_end]
    day = df[df["date"] == fold.test_start]
    model = LightGBMForecaster(strategy="recursive", params={"n_estimators": 50}).fit(history)
    recursive = model.predict(day.drop(columns="sales"))

    full = df[df["date"] <= fold.test_start]
    X = build_features(full, log_sales_wide(full), LAG_SPECS["recursive"]).loc[day.index, model.features_]
    direct = pd.Series(np.expm1(model.model_.predict(X)), index=day.index, name="yhat")
    pd.testing.assert_series_equal(recursive, direct, rtol=1e-9)

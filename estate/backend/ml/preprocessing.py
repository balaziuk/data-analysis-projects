"""Preprocessing and full pipeline construction.

Everything that learns from data (imputers, one-hot encoder, model) lives inside
one scikit-learn Pipeline so it is fitted on training data only.
No scaler is used: all models are tree-based.
"""
from __future__ import annotations

import numpy as np
from sklearn.base import RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .features import CATEGORICAL_INPUTS, MODEL_NUMERIC, DeriveFeatures


def build_preprocessor() -> ColumnTransformer:
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median"))])
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        [("num", numeric, MODEL_NUMERIC), ("cat", categorical, CATEGORICAL_INPUTS)],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def build_pipeline(model: RegressorMixin, reference_year: int) -> Pipeline:
    """raw inputs -> derived features -> imputation/encoding -> model (log1p target)."""
    return Pipeline(
        [
            ("features", DeriveFeatures(reference_year=reference_year)),
            ("preprocess", build_preprocessor()),
            (
                "model",
                TransformedTargetRegressor(
                    regressor=model,
                    func=np.log1p,
                    inverse_func=np.expm1,
                    check_inverse=False,
                ),
            ),
        ]
    )

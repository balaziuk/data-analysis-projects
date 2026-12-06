"""Loading, cleaning and the sklearn preprocessing pipeline for Telco Customer Churn.

Two kinds of steps live here, and the difference is what prevents data leakage:

* ``clean`` holds deterministic fixes that use no statistics of the data, so it is safe
  to run before the train/test split and gives the same result for one customer in the
  API as for the whole file in training.
* ``build_preprocessor`` holds steps that learn from data (median, mean/std, the list of
  categories). They must be fitted on the train part only, so they are returned unfitted
  and go inside a Pipeline, which also refits them on each CV fold.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_CSV = PROJECT_DIR / "data" / "raw" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"

TARGET = "Churn"
ID_COLUMN = "customerID"

NUMERIC_FEATURES = ["tenure", "MonthlyCharges", "TotalCharges"]
CATEGORICAL_FEATURES = [
    "gender",
    "SeniorCitizen",  # already 0/1, but it is a category, not a quantity
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]
# An explicit list keeps customerID and the target out of the model by construction.
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TEST_SIZE = 0.2
RANDOM_STATE = 42


def load_raw(path: Path = RAW_CSV) -> pd.DataFrame:
    """Read the CSV as is: TotalCharges stays text here, ``clean`` converts it."""
    if not Path(path).exists():
        raise FileNotFoundError(f"{path} not found. See data/raw/README.md for where to get it.")
    return pd.read_csv(path)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with TotalCharges converted to a number.

    The column is text because some rows hold a space instead of a number. A customer
    with tenure 0 has not been billed yet, so their total is really 0. Any other
    unparsable value stays NaN for the imputer in the sklearn pipeline, which is fitted
    on the train part only.
    """
    df = df.copy()
    total = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df["TotalCharges"] = total.mask(total.isna() & (df["tenure"] == 0), 0.0)
    return df


def split_data(
    df: pd.DataFrame, test_size: float = TEST_SIZE, random_state: int = RANDOM_STATE
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Stratified train/test split: both parts keep the same share of churned customers.

    Returns ``X_train, X_test, y_train, y_test``, where y is 1 for a customer who left.
    """
    X = df[FEATURES]
    y = (df[TARGET] == "Yes").astype(int).rename("churn")
    return train_test_split(X, y, test_size=test_size, stratify=y, random_state=random_state)


def build_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """Return an unfitted ColumnTransformer: numeric and categorical columns handled separately.

    ``scale_numeric`` matters for LogisticRegression, whose regularisation depends on the
    scale of the features. Trees split on thresholds and ignore scale, so they pass False.
    """
    numeric_steps = [("impute", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scale", StandardScaler()))

    # drop="if_binary" keeps one column for Yes/No features instead of two mirrored ones.
    # handle_unknown="ignore" encodes a category unseen in training as all zeros, so a new
    # value in the API or a batch CSV does not crash the prediction.
    encoder = OneHotEncoder(drop="if_binary", handle_unknown="ignore", sparse_output=False)

    return ColumnTransformer(
        [
            ("num", Pipeline(numeric_steps), NUMERIC_FEATURES),
            ("cat", encoder, CATEGORICAL_FEATURES),
        ],
        verbose_feature_names_out=False,  # "tenure", not "num__tenure": easier to read in SHAP plots
    )

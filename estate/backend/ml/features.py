"""Feature definitions and derived-feature engineering for EstateAI.

The model is trained on exactly the 15 user-facing inputs plus four derived
features computed from them. Because training and serving use the same columns,
there is no train/serve skew from silently defaulted columns.
"""
from __future__ import annotations

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

TARGET = "SalePrice"

NUMERIC_INPUTS: list[str] = [
    "GrLivArea",
    "TotalBsmtSF",
    "LotArea",
    "FullBath",
    "HalfBath",
    "BsmtFullBath",
    "OverallQual",
    "OverallCond",
    "YearBuilt",
    "YearRemodAdd",
    "GarageCars",
    "Fireplaces",
]
CATEGORICAL_INPUTS: list[str] = ["KitchenQual", "CentralAir", "Neighborhood"]
USER_FEATURES: list[str] = NUMERIC_INPUTS + CATEGORICAL_INPUTS

DERIVED_FEATURES: list[str] = ["TotalLivingArea", "HouseAge", "TotalBaths", "RemodAge"]
MODEL_NUMERIC: list[str] = NUMERIC_INPUTS + DERIVED_FEATURES
MODEL_COLUMNS: list[str] = MODEL_NUMERIC + CATEGORICAL_INPUTS

KITCHEN_QUALITIES: tuple[str, ...] = ("Ex", "Gd", "TA", "Fa")
NEIGHBORHOODS: tuple[str, ...] = (
    "Blmngtn", "Blueste", "BrDale", "BrkSide", "ClearCr", "CollgCr", "Crawfor",
    "Edwards", "Gilbert", "IDOTRR", "MeadowV", "Mitchel", "NAmes", "NoRidge",
    "NPkVill", "NridgHt", "NWAmes", "OldTown", "SWISU", "Sawyer", "SawyerW",
    "Somerst", "StoneBr", "Timber", "Veenker",
)

FEATURE_LABELS: dict[str, str] = {
    "GrLivArea": "Above Ground Living Area",
    "TotalBsmtSF": "Total Basement Area",
    "LotArea": "Lot Size",
    "FullBath": "Full Bathrooms",
    "HalfBath": "Half Bathrooms",
    "BsmtFullBath": "Basement Full Bathrooms",
    "OverallQual": "Overall Quality",
    "OverallCond": "Overall Condition",
    "YearBuilt": "Year Built",
    "YearRemodAdd": "Year Remodeled",
    "GarageCars": "Garage Capacity",
    "Fireplaces": "Fireplaces",
    "KitchenQual": "Kitchen Quality",
    "CentralAir": "Central Air",
    "Neighborhood": "Neighborhood",
    "TotalLivingArea": "Total Living Area (above ground + basement)",
    "HouseAge": "House Age at Sale",
    "TotalBaths": "Total Bathrooms",
    "RemodAge": "Years Since Remodel",
}


class DeriveFeatures(BaseEstimator, TransformerMixin):
    """Adds TotalLivingArea, HouseAge, TotalBaths and RemodAge.

    ``YrSold`` is used when present (training). At inference the column is absent
    and ``reference_year`` (the most common sale year in the training data) is used.
    Ages are clipped at zero (a few homes sold before the recorded build year).
    """

    def __init__(self, reference_year: int = 2009):
        self.reference_year = reference_year

    def fit(self, X: pd.DataFrame, y=None):  # noqa: N803
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:  # noqa: N803
        missing = [c for c in USER_FEATURES if c not in X.columns]
        if missing:
            raise ValueError(f"Missing required input columns: {missing}")
        frame = X.copy()
        sold = frame["YrSold"] if "YrSold" in frame.columns else self.reference_year
        frame["TotalLivingArea"] = frame["GrLivArea"] + frame["TotalBsmtSF"]
        frame["HouseAge"] = (sold - frame["YearBuilt"]).clip(lower=0)
        frame["TotalBaths"] = (
            frame["FullBath"] + 0.5 * frame["HalfBath"] + frame["BsmtFullBath"]
        )
        frame["RemodAge"] = (sold - frame["YearRemodAdd"]).clip(lower=0)
        return frame[MODEL_COLUMNS]

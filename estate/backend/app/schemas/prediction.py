"""Pydantic v2 request/response models."""
from __future__ import annotations

from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from ml.features import NEIGHBORHOODS, USER_FEATURES

KitchenQuality = Literal["Ex", "Gd", "TA", "Fa"]
Neighborhood = Literal[NEIGHBORHOODS]  # type: ignore[valid-type]

CURRENT_YEAR = date.today().year


class PropertyInput(BaseModel):
    """The 15 user-facing property details. Bounds follow the training data range."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "gr_liv_area": 1710, "total_bsmt_sf": 856, "lot_area": 8450,
                "full_bath": 2, "half_bath": 1, "bsmt_full_bath": 1,
                "overall_qual": 7, "overall_cond": 5, "year_built": 2003,
                "year_remod_add": 2003, "kitchen_qual": "Gd", "garage_cars": 2,
                "fireplaces": 0, "central_air": True, "neighborhood": "CollgCr",
            }
        },
    )

    # Dimensions
    gr_liv_area: int = Field(ge=300, le=6000, description="Above ground living area (sq ft)")
    total_bsmt_sf: int = Field(ge=0, le=6500, description="Total basement area (sq ft); 0 if none")
    lot_area: int = Field(ge=1000, le=250000, description="Lot size (sq ft)")
    full_bath: int = Field(ge=0, le=4, description="Full bathrooms above ground")
    half_bath: int = Field(ge=0, le=3, description="Half bathrooms above ground")
    bsmt_full_bath: int = Field(ge=0, le=3, description="Full bathrooms in the basement")

    # Condition
    overall_qual: int = Field(ge=1, le=10, description="Overall material and finish quality (1-10)")
    overall_cond: int = Field(ge=1, le=9, description="Overall condition (1-9)")
    year_built: int = Field(ge=1800, le=CURRENT_YEAR, description="Original construction year")
    year_remod_add: int = Field(ge=1800, le=CURRENT_YEAR, description="Remodel year (= build year if none)")
    kitchen_qual: KitchenQuality = Field(description="Ex=Excellent, Gd=Good, TA=Typical/Average, Fa=Fair")

    # Amenities
    garage_cars: int = Field(ge=0, le=5, description="Garage capacity in cars; 0 if none")
    fireplaces: int = Field(ge=0, le=4, description="Number of fireplaces")
    central_air: bool = Field(description="Central air conditioning")
    neighborhood: Neighborhood = Field(description="Ames, Iowa neighborhood code")

    @field_validator("year_remod_add")
    @classmethod
    def remodel_not_before_build(cls, value: int, info: ValidationInfo) -> int:
        built = info.data.get("year_built")
        if built is not None and value < built:
            raise ValueError("year_remod_add cannot be earlier than year_built")
        return value

    def to_frame(self) -> pd.DataFrame:
        """One-row DataFrame using the column names the training pipeline expects."""
        row = {
            "GrLivArea": self.gr_liv_area,
            "TotalBsmtSF": self.total_bsmt_sf,
            "LotArea": self.lot_area,
            "FullBath": self.full_bath,
            "HalfBath": self.half_bath,
            "BsmtFullBath": self.bsmt_full_bath,
            "OverallQual": self.overall_qual,
            "OverallCond": self.overall_cond,
            "YearBuilt": self.year_built,
            "YearRemodAdd": self.year_remod_add,
            "KitchenQual": self.kitchen_qual,
            "GarageCars": self.garage_cars,
            "Fireplaces": self.fireplaces,
            "CentralAir": "Y" if self.central_air else "N",
            "Neighborhood": self.neighborhood,
        }
        return pd.DataFrame([row], columns=USER_FEATURES)


class PredictionResponse(BaseModel):
    predicted_price: float
    model_used: str
    currency: Literal["USD"] = "USD"


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class MetricSet(BaseModel):
    mae: float
    rmse: float
    r2: float
    mape: float


class ModelComparisonEntry(BaseModel):
    model: str
    is_selected: bool
    mae: float
    rmse: float
    r2: float
    mape: float
    cv: MetricSet


class FeatureImportanceEntry(BaseModel):
    feature: str
    label: str
    importance: float


class ModelInfoResponse(BaseModel):
    model_name: str
    trained_at: str
    n_train: int
    n_test: int
    cv_folds: int
    reference_year: int
    target_transform: str
    selection_criterion: str
    metrics: MetricSet
    cv_metrics: MetricSet
    comparison: list[ModelComparisonEntry]
    feature_importances: list[FeatureImportanceEntry]

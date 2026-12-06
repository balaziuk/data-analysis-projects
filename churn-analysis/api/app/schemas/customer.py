"""Pydantic v2 model of one customer, shared by /predict and each row of /predict/batch."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.preprocessing import FEATURES

YesNo = Literal["Yes", "No"]
InternetAddon = Literal["Yes", "No", "No internet service"]

# The six services that exist only for customers with internet.
INTERNET_ADDONS = ("OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies")


class Customer(BaseModel):
    """Field names match the CSV columns, so a Kaggle row can be sent as is.

    Strict validation matters here. The encoder would silently turn an unknown category
    into all zeros (a customer "with no contract type") and still return a number.
    """

    model_config = ConfigDict(extra="forbid")

    customerID: str | None = None
    gender: Literal["Female", "Male"]
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: YesNo
    Dependents: YesNo
    tenure: int = Field(ge=0, le=120, description="Months with the company")
    PhoneService: YesNo
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: InternetAddon
    OnlineBackup: InternetAddon
    DeviceProtection: InternetAddon
    TechSupport: InternetAddon
    StreamingTV: InternetAddon
    StreamingMovies: InternetAddon
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: YesNo
    PaymentMethod: Literal["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]
    MonthlyCharges: float = Field(gt=0, le=1000)
    TotalCharges: float | None = Field(default=None, ge=0, description="Estimated as tenure x MonthlyCharges if empty")

    @field_validator("TotalCharges", mode="before")
    @classmethod
    def blank_total_is_empty(cls, value):
        """The raw CSV holds a space here for new customers."""
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def services_are_consistent(self) -> "Customer":
        """Reject combinations that cannot exist, such as tech support without internet."""
        no_internet = self.InternetService == "No"
        for name in INTERNET_ADDONS:
            if (getattr(self, name) == "No internet service") != no_internet:
                raise ValueError(f"{name}='{getattr(self, name)}' contradicts InternetService='{self.InternetService}'")
        if (self.MultipleLines == "No phone service") != (self.PhoneService == "No"):
            raise ValueError(f"MultipleLines='{self.MultipleLines}' contradicts PhoneService='{self.PhoneService}'")
        return self

    @property
    def total_charges_estimated(self) -> bool:
        return self.TotalCharges is None and self.tenure > 0

    def features(self) -> dict:
        """The model's input columns. A missing total is estimated: on the Kaggle data it
        correlates with tenure x MonthlyCharges at 0.9996, and for tenure 0 the result is
        exactly 0, the same as clean() gives in training.
        """
        row = {name: getattr(self, name) for name in FEATURES}
        if row["TotalCharges"] is None:
            row["TotalCharges"] = self.tenure * self.MonthlyCharges
        return row

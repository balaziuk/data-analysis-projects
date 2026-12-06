"""Pydantic v2 request models."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.data import FAMILIES, STORES
from src.evaluate import HORIZON
from src.forecast import SERVED_MODELS

Family = Literal[tuple(FAMILIES)]  # type: ignore[valid-type]
ModelName = Literal[tuple(SERVED_MODELS)]  # type: ignore[valid-type]


class SeriesParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    store: int = Field(description=f"One of {STORES}")
    family: Family

    @field_validator("store")
    @classmethod
    def known_store(cls, value: int) -> int:
        if value not in STORES:
            raise ValueError(f"store must be one of {STORES}")
        return value


class HistoryQuery(SeriesParams):
    """Query string of GET /api/history."""

    days: int | None = Field(default=None, ge=7, le=2000, description="Only the last N days")


class ForecastRequest(SeriesParams):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"store": 44, "family": "GROCERY I", "horizon": 28, "model": "lightgbm"}},
    )

    horizon: int = Field(default=HORIZON, ge=1, le=HORIZON, description="Days ahead (1-28)")
    model: ModelName | None = Field(default=None, description="Defaults to the best model in metrics.json")

"""HTTP routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.schemas.prediction import (
    HealthResponse,
    ModelInfoResponse,
    PredictionResponse,
    PropertyInput,
)
from app.services.model_service import ModelNotLoadedError, ModelService

router = APIRouter()


def get_model_service(request: Request) -> ModelService:
    return request.app.state.model_service


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/model-info", response_model=ModelInfoResponse, tags=["model"])
def model_info(service: ModelService = Depends(get_model_service)) -> ModelInfoResponse:
    try:
        return service.model_info()
    except ModelNotLoadedError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/predict/price", response_model=PredictionResponse, tags=["prediction"])
def predict_price(
    payload: PropertyInput, service: ModelService = Depends(get_model_service)
) -> PredictionResponse:
    try:
        price = service.predict_price(payload)
        return PredictionResponse(predicted_price=price, model_used=service.model_name)
    except ModelNotLoadedError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

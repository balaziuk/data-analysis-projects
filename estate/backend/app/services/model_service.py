"""Loads the persisted pipeline once and serves predictions and metadata."""
from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from app.schemas.prediction import ModelInfoResponse, PropertyInput

logger = logging.getLogger(__name__)

TOP_N_IMPORTANCES = 10


class ModelNotLoadedError(RuntimeError):
    """Raised when a prediction is requested before the artifact is loaded."""


class ModelService:
    def __init__(self, model_path: Path):
        self.model_path = Path(model_path)
        self._pipeline: Any = None
        self._metadata: dict[str, Any] = {}
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self._pipeline is not None

    def load(self) -> None:
        """Load the joblib artifact. Raises FileNotFoundError if it does not exist."""
        if not self.model_path.is_file():
            raise FileNotFoundError(
                f"Model artifact not found at {self.model_path}. "
                "Run `python -m ml.train` from the backend directory first."
            )
        artifact = joblib.load(self.model_path)
        with self._lock:
            self._pipeline = artifact["pipeline"]
            self._metadata = artifact["metadata"]
        logger.info("Loaded %s from %s", self._metadata.get("model_name"), self.model_path)

    @property
    def model_name(self) -> str:
        self._require_loaded()
        return str(self._metadata["model_name"])

    def predict_price(self, prop: PropertyInput) -> float:
        """Predicted sale price in USD, rounded to whole dollars."""
        self._require_loaded()
        price = float(self._pipeline.predict(prop.to_frame())[0])
        if not np.isfinite(price):
            raise ValueError("Model returned a non-finite prediction")
        return float(round(price))

    def model_info(self) -> ModelInfoResponse:
        self._require_loaded()
        meta = self._metadata
        return ModelInfoResponse(
            model_name=meta["model_name"],
            trained_at=meta["trained_at"],
            n_train=meta["n_train"],
            n_test=meta["n_test"],
            cv_folds=meta["cv_folds"],
            reference_year=meta["reference_year"],
            target_transform=meta["target_transform"],
            selection_criterion=meta["selection_criterion"],
            metrics=meta["metrics"],
            cv_metrics=meta["cv_metrics"],
            comparison=meta["comparison"],
            feature_importances=meta["feature_importances"][:TOP_N_IMPORTANCES],
        )

    def _require_loaded(self) -> None:
        if not self.is_loaded:
            raise ModelNotLoadedError("Model artifact is not loaded")

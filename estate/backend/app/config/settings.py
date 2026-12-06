"""Runtime configuration, read from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    model_path: Path
    cors_origins: tuple[str, ...]


@lru_cache
def get_settings() -> Settings:
    default_model = BACKEND_DIR / "models" / "house_price_pipeline.joblib"
    origins = os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8080,http://localhost:3000"
    )
    return Settings(
        model_path=Path(os.environ.get("MODEL_PATH", str(default_model))),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
    )

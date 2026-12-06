"""Runtime configuration, read from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

# models/ sits next to app/ in the Docker image and next to api/ in the repo.
_ROOTS = (Path(__file__).resolve().parents[2], Path(__file__).resolve().parents[3])
DEFAULT_MODELS_DIR = next((r / "models" for r in _ROOTS if (r / "models").is_dir()), _ROOTS[1] / "models")


@dataclass(frozen=True)
class Settings:
    models_dir: Path
    cors_origins: tuple[str, ...]


@lru_cache
def get_settings() -> Settings:
    origins = os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:8080,http://localhost:3000"
    )
    return Settings(
        models_dir=Path(os.environ.get("MODELS_DIR", str(DEFAULT_MODELS_DIR))),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
    )

"""Demand forecast API entrypoint (``gunicorn app.main:app``)."""
from __future__ import annotations

import logging

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from app.api.routes import bp
from app.config.settings import get_settings
from app.services.forecast_service import ArtifactsNotLoadedError, ForecastService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("demand-forecast")


def create_app(service: ForecastService | None = None) -> Flask:
    settings = get_settings()
    app = Flask(__name__)
    app.json.sort_keys = False

    if service is None:
        service = ForecastService(settings.models_dir)
        service.load()  # fail fast: no artifacts -> the container does not start
    app.extensions["forecast_service"] = service

    CORS(app, resources={r"/api/*": {"origins": list(settings.cors_origins)}}, methods=["GET", "POST"])
    app.register_blueprint(bp)

    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException):
        return jsonify({"detail": exc.description}), exc.code

    @app.errorhandler(ArtifactsNotLoadedError)
    def not_loaded(exc: ArtifactsNotLoadedError):
        return jsonify({"detail": str(exc)}), 503

    @app.errorhandler(Exception)
    def unhandled(exc: Exception):
        logger.exception("Unhandled error")
        return jsonify({"detail": "Internal server error"}), 500

    return app


app = create_app()

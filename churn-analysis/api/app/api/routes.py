"""HTTP routes, all under /api."""
from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError

from app.schemas.customer import Customer
from app.services.churn_service import BatchFileError, ChurnService

bp = Blueprint("api", __name__, url_prefix="/api")


def service() -> ChurnService:
    return current_app.extensions["churn_service"]


def error_422(loc: str, msg: str):
    return jsonify({"detail": [{"loc": [loc], "msg": msg}]}), 422


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@bp.post("/predict")
def predict():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_422("body", "JSON object expected")
    try:
        customer = Customer.model_validate(payload)
    except ValidationError as exc:
        detail = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_url=False)]
        return jsonify({"detail": detail}), 422
    return jsonify(service().predict(customer))


@bp.post("/predict/batch")
def predict_batch():
    upload = request.files.get("file")
    if upload is None:
        return error_422("file", "Upload a CSV as the multipart field 'file'")
    try:
        return jsonify(service().predict_batch(upload.read()))
    except BatchFileError as exc:
        return error_422("file", str(exc))


@bp.get("/metrics")
def metrics():
    return jsonify(service().metrics)


@bp.get("/feature-importance")
def feature_importance():
    return jsonify(service().feature_importance)


@bp.get("/summary")
def summary():
    """Dashboard aggregates, computed by python -m src.train. Not in the original list of
    endpoints, but the API has no raw data to compute them from."""
    return jsonify(service().summary)

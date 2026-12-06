"""HTTP routes, all under /api."""
from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError

from app.schemas.forecast import ForecastRequest, HistoryQuery
from app.services.forecast_service import ForecastService, to_records

bp = Blueprint("api", __name__, url_prefix="/api")

HISTORY_COLUMNS = ["date", "sales", "onpromotion", "is_holiday", "is_event", "is_closed", "is_missing"]
FORECAST_COLUMNS = ["date", "h", "yhat", "lower", "upper", "onpromotion", "promo_source", "is_holiday", "is_closed"]


def service() -> ForecastService:
    return current_app.extensions["forecast_service"]


def validation_error(exc: ValidationError):
    detail = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_url=False)]
    return jsonify({"detail": detail}), 422


@bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/stores")
def stores():
    return jsonify(service().stores())


@bp.get("/families")
def families():
    return jsonify(service().families())


@bp.get("/history")
def history():
    try:
        query = HistoryQuery.model_validate(request.args.to_dict())
    except ValidationError as exc:
        return validation_error(exc)
    rows = service().series_history(query.store, query.family, query.days)
    return jsonify({"store": query.store, "family": query.family, "points": to_records(rows, HISTORY_COLUMNS)})


@bp.post("/forecast")
def forecast():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"detail": [{"loc": ["body"], "msg": "JSON object expected"}]}), 422
    try:
        body = ForecastRequest.model_validate(payload)
    except ValidationError as exc:
        return validation_error(exc)
    svc = service()
    model = body.model or svc.best_model
    rows = svc.forecast(body.store, body.family, body.horizon, model)
    return jsonify({
        "store": body.store,
        "family": body.family,
        "model": model,
        "horizon": body.horizon,
        "origin": svc.data_end.date().isoformat(),
        "interval": 0.8,
        "points": to_records(rows, FORECAST_COLUMNS),
    })


@bp.get("/metrics")
def metrics():
    return jsonify(service().metrics)


@bp.get("/summary")
def summary():
    return jsonify(service().summary())

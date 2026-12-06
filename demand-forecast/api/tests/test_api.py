"""API tests. Require the artifacts in models/ (`python -m src.train`)."""
from __future__ import annotations

import pytest

from app.main import app as flask_app
from src.data import FAMILIES, STORES
from src.forecast import SERVED_MODELS


@pytest.fixture(scope="module")
def client():
    return flask_app.test_client()


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.get_json() == {"status": "ok"}


def test_stores_and_families(client):
    stores = client.get("/api/stores").get_json()
    assert [s["store_nbr"] for s in stores] == sorted(STORES)
    assert {"city", "state", "type", "cluster"} <= set(stores[0])
    assert client.get("/api/families").get_json() == sorted(FAMILIES)


def test_history_returns_full_daily_series(client):
    body = client.get("/api/history?store=44&family=GROCERY%20I").get_json()
    points = body["points"]
    assert body["store"] == 44 and len(points) > 1600
    assert points[0]["date"] == "2013-01-01" and points[-1]["date"] == "2017-08-15"
    assert {"sales", "onpromotion", "is_holiday", "is_closed", "is_missing"} <= set(points[0])


def test_history_days_filter(client):
    points = client.get("/api/history?store=3&family=DAIRY&days=30").get_json()["points"]
    assert len(points) == 30


@pytest.mark.parametrize("query", ["store=999&family=DAIRY", "store=3&family=TOYS", "store=abc&family=DAIRY", "family=DAIRY"])
def test_history_rejects_bad_query(client, query):
    assert client.get(f"/api/history?{query}").status_code == 422


@pytest.mark.parametrize("model", list(SERVED_MODELS))
def test_forecast_every_model(client, model):
    r = client.post("/api/forecast", json={"store": 44, "family": "GROCERY I", "horizon": 28, "model": model})
    assert r.status_code == 200, r.get_json()
    body = r.get_json()
    assert body["model"] == model and body["origin"] == "2017-08-15" and body["interval"] == 0.8
    points = body["points"]
    assert len(points) == 28
    assert points[0]["date"] == "2017-08-16" and points[0]["h"] == 1
    for p in points:
        assert 0 <= p["lower"] <= p["yhat"] <= p["upper"]
        assert p["yhat"] > 0


def test_forecast_defaults_to_best_model_and_horizon(client):
    body = client.post("/api/forecast", json={"store": 3, "family": "BEVERAGES"}).get_json()
    metrics = client.get("/api/metrics").get_json()
    assert body["model"] == metrics["best_model"]
    assert len(body["points"]) == 28


def test_forecast_horizon_is_a_prefix_of_the_full_forecast(client):
    short = client.post("/api/forecast", json={"store": 40, "family": "MEATS", "horizon": 7, "model": "lightgbm"}).get_json()
    full = client.post("/api/forecast", json={"store": 40, "family": "MEATS", "horizon": 28, "model": "lightgbm"}).get_json()
    assert short["points"] == full["points"][:7]


def test_forecast_is_deterministic(client):
    payload = {"store": 11, "family": "PRODUCE", "horizon": 14, "model": "prophet"}
    assert client.post("/api/forecast", json=payload).get_json() == client.post("/api/forecast", json=payload).get_json()


@pytest.mark.parametrize(
    "payload",
    [
        {"store": 44, "family": "GROCERY I", "horizon": 0},
        {"store": 44, "family": "GROCERY I", "horizon": 29},
        {"store": 44, "family": "GROCERY I", "model": "arima"},
        {"store": 1, "family": "GROCERY I"},
        {"store": 44, "family": "grocery"},
        {"store": 44, "family": "GROCERY I", "extra": 1},
        {"family": "GROCERY I"},
    ],
)
def test_forecast_rejects_invalid_payload(client, payload):
    r = client.post("/api/forecast", json=payload)
    assert r.status_code == 422
    assert r.get_json()["detail"]


def test_forecast_rejects_non_json(client):
    assert client.post("/api/forecast", data="nope", content_type="text/plain").status_code == 422


def test_metrics_has_all_backtested_models(client):
    body = client.get("/api/metrics").get_json()
    names = {m["model"] for m in body["models"]}
    assert set(SERVED_MODELS) <= names
    assert body["protocol"]["n_folds"] == 12 and body["protocol"]["horizon_days"] == 28
    wapes = [m["wape"] for m in body["models"]]
    assert wapes == sorted(wapes)
    best = next(m for m in body["models"] if m["model"] == body["best_model"])
    assert best["served"] and best["wape"] == min(m["wape"] for m in body["models"] if m["served"])


def test_summary(client):
    body = client.get("/api/summary").get_json()
    assert body["n_series"] == 64 and body["data_end"] == "2017-08-15"
    assert len(body["forecast_daily"]) == 28 and len(body["daily"]) == 90
    assert body["forecast_next_28"] > 0 and body["best_wape"] < body["baseline_wape"]


def test_unknown_route_is_json_404(client):
    r = client.get("/api/nope")
    assert r.status_code == 404 and "detail" in r.get_json()

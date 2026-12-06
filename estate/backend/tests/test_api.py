"""API and artifact tests. Requires the trained artifact (`python -m ml.train`)."""
from __future__ import annotations

import copy

import joblib
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import app
from ml.features import MODEL_COLUMNS, USER_FEATURES

VALID = {
    "gr_liv_area": 1710, "total_bsmt_sf": 856, "lot_area": 8450,
    "full_bath": 2, "half_bath": 1, "bsmt_full_bath": 1,
    "overall_qual": 7, "overall_cond": 5, "year_built": 2003,
    "year_remod_add": 2003, "kitchen_qual": "Gd", "garage_cars": 2,
    "fireplaces": 0, "central_air": True, "neighborhood": "CollgCr",
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs lifespan -> loads the model
        yield c


# ---------- artifact ----------
def test_model_artifact_loads_and_predicts():
    artifact = joblib.load(get_settings().model_path)
    assert set(artifact) == {"pipeline", "metadata"}
    pipeline = artifact["pipeline"]
    row = pd.DataFrame([{
        "GrLivArea": 1500, "TotalBsmtSF": 800, "LotArea": 9000, "FullBath": 2, "HalfBath": 0,
        "BsmtFullBath": 0, "OverallQual": 6, "OverallCond": 5, "YearBuilt": 1990,
        "YearRemodAdd": 1990, "KitchenQual": "TA", "GarageCars": 2, "Fireplaces": 1,
        "CentralAir": "Y", "Neighborhood": "NAmes",
    }], columns=USER_FEATURES)
    pred = pipeline.predict(row)
    assert pred.shape == (1,) and np.isfinite(pred[0]) and pred[0] > 0


def test_pipeline_ignores_unseen_categories():
    pipeline = joblib.load(get_settings().model_path)["pipeline"]
    row = pd.DataFrame([{**{k: 1 for k in USER_FEATURES}, "KitchenQual": "??",
                         "CentralAir": "Y", "Neighborhood": "Atlantis",
                         "YearBuilt": 1990, "YearRemodAdd": 1990, "OverallQual": 5}])
    assert np.isfinite(pipeline.predict(row)[0])


def test_derived_features_are_computed():
    pipeline = joblib.load(get_settings().model_path)["pipeline"]
    row = pd.DataFrame([{
        "GrLivArea": 1000, "TotalBsmtSF": 500, "LotArea": 8000, "FullBath": 1, "HalfBath": 2,
        "BsmtFullBath": 1, "OverallQual": 5, "OverallCond": 5, "YearBuilt": 1999,
        "YearRemodAdd": 2004, "KitchenQual": "TA", "GarageCars": 1, "Fireplaces": 0,
        "CentralAir": "Y", "Neighborhood": "NAmes",
    }])
    out = pipeline.named_steps["features"].transform(row)
    assert list(out.columns) == MODEL_COLUMNS
    ref = pipeline.named_steps["features"].reference_year
    assert out.loc[0, "TotalLivingArea"] == 1500
    assert out.loc[0, "TotalBaths"] == 1 + 0.5 * 2 + 1
    assert out.loc[0, "HouseAge"] == ref - 1999
    assert out.loc[0, "RemodAge"] == ref - 2004


# ---------- /health ----------
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# ---------- /model-info ----------
def test_model_info_has_real_metrics_and_top10_importances(client):
    r = client.get("/model-info")
    assert r.status_code == 200
    body = r.json()
    assert body["model_name"] in {"RandomForestRegressor", "XGBoostRegressor", "LGBMRegressor"}
    assert set(body["metrics"]) == {"mae", "rmse", "r2", "mape"}
    assert 0 < body["metrics"]["r2"] < 1 and body["metrics"]["mae"] > 0
    assert len(body["feature_importances"]) == 10
    importances = [f["importance"] for f in body["feature_importances"]]
    assert importances == sorted(importances, reverse=True)
    assert len(body["comparison"]) == 3
    assert sum(m["is_selected"] for m in body["comparison"]) == 1


# ---------- /predict/price: valid ----------
def test_predict_valid(client):
    r = client.post("/predict/price", json=VALID)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"predicted_price", "model_used", "currency"}
    assert body["currency"] == "USD"
    assert isinstance(body["predicted_price"], float)
    assert 30_000 < body["predicted_price"] < 800_000
    assert body["model_used"] == client.get("/model-info").json()["model_name"]


def test_predict_is_deterministic(client):
    a = client.post("/predict/price", json=VALID).json()["predicted_price"]
    b = client.post("/predict/price", json=VALID).json()["predicted_price"]
    assert a == b


def test_predict_responds_sensibly_to_quality_and_size(client):
    low = {**VALID, "overall_qual": 3}
    high = {**VALID, "overall_qual": 9}
    assert (client.post("/predict/price", json=high).json()["predicted_price"]
            > client.post("/predict/price", json=low).json()["predicted_price"])
    small = {**VALID, "gr_liv_area": 900, "total_bsmt_sf": 0}
    big = {**VALID, "gr_liv_area": 3000, "total_bsmt_sf": 1500}
    assert (client.post("/predict/price", json=big).json()["predicted_price"]
            > client.post("/predict/price", json=small).json()["predicted_price"])


def test_predict_accepts_no_basement_no_garage(client):
    payload = {**VALID, "total_bsmt_sf": 0, "bsmt_full_bath": 0, "garage_cars": 0, "central_air": False}
    assert client.post("/predict/price", json=payload).status_code == 200


# ---------- /predict/price: invalid ----------
@pytest.mark.parametrize(
    "field,value",
    [
        ("overall_qual", 11),
        ("overall_qual", 0),
        ("overall_cond", 10),
        ("gr_liv_area", 50),
        ("gr_liv_area", "large"),
        ("lot_area", -5),
        ("full_bath", 9),
        ("year_built", 1700),
        ("year_built", 3000),
        ("kitchen_qual", "Excellent"),
        ("neighborhood", "Atlantis"),
        ("central_air", "maybe"),
        ("garage_cars", 2.5),
    ],
)
def test_predict_rejects_out_of_range_or_wrong_type(client, field, value):
    r = client.post("/predict/price", json={**VALID, field: value})
    assert r.status_code == 422
    locs = [err["loc"][-1] for err in r.json()["detail"]]
    assert field in locs


def test_predict_rejects_missing_field(client):
    payload = copy.deepcopy(VALID)
    del payload["neighborhood"]
    r = client.post("/predict/price", json=payload)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"][-1] == "neighborhood"


def test_predict_rejects_unknown_field(client):
    r = client.post("/predict/price", json={**VALID, "pool_area": 500})
    assert r.status_code == 422


def test_predict_rejects_remodel_before_build(client):
    r = client.post("/predict/price", json={**VALID, "year_built": 2000, "year_remod_add": 1990})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"][-1] == "year_remod_add"


def test_predict_rejects_empty_body(client):
    assert client.post("/predict/price", json={}).status_code == 422

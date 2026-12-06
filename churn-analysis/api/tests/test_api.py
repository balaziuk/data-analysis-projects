"""The API against the real artifacts in models/."""
import io

import pandas as pd
import pytest

from app.main import create_app
from src.preprocessing import RAW_CSV

CUSTOMER = {
    "gender": "Female",
    "SeniorCitizen": 0,
    "Partner": "No",
    "Dependents": "No",
    "tenure": 2,
    "PhoneService": "Yes",
    "MultipleLines": "No",
    "InternetService": "Fiber optic",
    "OnlineSecurity": "No",
    "OnlineBackup": "No",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "No",
    "StreamingMovies": "No",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 95.0,
    "TotalCharges": 190.0,
}
LOYAL = {
    **CUSTOMER,
    "tenure": 70,
    "Partner": "Yes",
    "Dependents": "Yes",
    "InternetService": "DSL",
    "OnlineSecurity": "Yes",
    "TechSupport": "Yes",
    "Contract": "Two year",
    "PaymentMethod": "Credit card (automatic)",
    "MonthlyCharges": 60.0,
    "TotalCharges": 4200.0,
}


@pytest.fixture(scope="module")
def client():
    return create_app().test_client()


def upload(client, content: bytes, name="customers.csv"):
    return client.post("/api/predict/batch", data={"file": (io.BytesIO(content), name)}, content_type="multipart/form-data")


def csv_of(*rows: dict) -> bytes:
    return pd.DataFrame(rows).to_csv(index=False).encode()


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_predict_returns_everything_promised(client):
    response = client.post("/api/predict", json=CUSTOMER)
    assert response.status_code == 200
    body = response.get_json()
    assert 0 <= body["churn_probability"] <= 1
    assert body["risk_level"] in {"low", "medium", "high"}
    assert len(body["top_factors"]) == 5
    assert {"feature", "value", "shap", "direction"} == set(body["top_factors"][0])
    assert body["recommendations"]


def test_risky_customer_gets_the_rules_from_the_guide(client):
    body = client.post("/api/predict", json=CUSTOMER).get_json()
    assert body["risk_level"] == "high"
    codes = [r["code"] for r in body["recommendations"]]
    assert codes[:3] == ["offer_annual_contract", "free_tech_support", "review_pricing"]
    assert len(codes) <= 5


def test_loyal_customer_is_low_risk_without_offers(client):
    body = client.post("/api/predict", json=LOYAL).get_json()
    assert body["risk_level"] == "low"
    assert body["should_contact"] is False
    assert body["recommendations"] == []


def test_prediction_does_not_train_or_change_between_calls(client):
    first = client.post("/api/predict", json=CUSTOMER).get_json()
    second = client.post("/api/predict", json=CUSTOMER).get_json()
    assert first == second


def test_total_charges_can_be_left_out(client):
    payload = {k: v for k, v in CUSTOMER.items() if k != "TotalCharges"}
    body = client.post("/api/predict", json=payload).get_json()
    assert body["total_charges_estimated"] is True
    # 2 x 95 equals the given 190, so the estimate must give the same prediction.
    assert body["churn_probability"] == client.post("/api/predict", json=CUSTOMER).get_json()["churn_probability"]


@pytest.mark.parametrize(
    "change, field",
    [
        ({"Contract": "Three year"}, "Contract"),
        ({"tenure": -1}, "tenure"),
        ({"MonthlyCharges": 0}, "MonthlyCharges"),
        ({"SeniorCitizen": 2}, "SeniorCitizen"),
        ({"unexpected": 1}, "unexpected"),
    ],
)
def test_bad_values_are_rejected_with_the_field_name(client, change, field):
    response = client.post("/api/predict", json={**CUSTOMER, **change})
    assert response.status_code == 422
    assert field in str(response.get_json()["detail"])


def test_missing_field_is_rejected(client):
    payload = {k: v for k, v in CUSTOMER.items() if k != "Contract"}
    assert client.post("/api/predict", json=payload).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"TechSupport": "No internet service"},  # internet is Fiber optic
        {"InternetService": "No"},  # add-ons still say "No", not "No internet service"
        {"MultipleLines": "No phone service"},  # phone service is Yes
    ],
)
def test_impossible_combinations_are_rejected(client, change):
    assert client.post("/api/predict", json={**CUSTOMER, **change}).status_code == 422


def test_non_json_body_is_422_not_500(client):
    response = client.post("/api/predict", data="not json", content_type="text/plain")
    assert response.status_code == 422


def test_batch_scores_and_sorts_by_risk(client):
    body = upload(client, csv_of({**LOYAL, "customerID": "safe"}, {**CUSTOMER, "customerID": "risky"})).get_json()
    assert [c["customerID"] for c in body["customers"]] == ["risky", "safe"]
    assert body["summary"]["customers"] == 2
    assert body["summary"]["risk_levels"]["high"] == 1
    assert body["errors"] == []


def test_batch_gives_the_same_probability_as_single_predict(client):
    single = client.post("/api/predict", json=CUSTOMER).get_json()["churn_probability"]
    assert upload(client, csv_of(CUSTOMER)).get_json()["customers"][0]["churn_probability"] == single


def test_batch_keeps_good_rows_and_reports_bad_ones(client):
    body = upload(client, csv_of(CUSTOMER, {**CUSTOMER, "Contract": "Three year"})).get_json()
    assert body["summary"]["customers"] == 1
    assert body["summary"]["rejected_rows"] == 1
    assert body["errors"][0]["line"] == 3
    assert body["errors"][0]["field"] == "Contract"


def test_batch_ignores_the_churn_label(client):
    without = upload(client, csv_of(CUSTOMER)).get_json()
    with_yes = upload(client, csv_of({**CUSTOMER, "Churn": "Yes"})).get_json()
    with_no = upload(client, csv_of({**CUSTOMER, "Churn": "No"})).get_json()
    assert without["customers"] == with_yes["customers"] == with_no["customers"]


def test_batch_accepts_blank_total_charges(client):
    new_customer = {**CUSTOMER, "tenure": 0, "TotalCharges": " "}
    assert upload(client, csv_of(new_customer)).get_json()["summary"]["customers"] == 1


def test_batch_accepts_excel_byte_order_mark(client):
    response = upload(client, b"\xef\xbb\xbf" + csv_of(CUSTOMER))
    assert response.status_code == 200


@pytest.mark.parametrize(
    "content, fragment",
    [
        (b"", "Cannot read"),
        (b"\xff\xfe\x00bad", "Cannot read"),
        (b"a,b\n1,2\n", "Missing columns"),
    ],
)
def test_unusable_files_are_422(client, content, fragment):
    response = upload(client, content)
    assert response.status_code == 422
    assert fragment in str(response.get_json()["detail"])


def test_header_only_file_is_422(client):
    assert upload(client, csv_of(CUSTOMER).split(b"\n")[0] + b"\n").status_code == 422


def test_file_with_only_bad_rows_is_422(client):
    response = upload(client, csv_of({**CUSTOMER, "Contract": "Three year"}))
    assert response.status_code == 422
    assert "Contract" in str(response.get_json()["detail"])


def test_batch_without_file_is_422(client):
    assert client.post("/api/predict/batch").status_code == 422


def test_metrics_and_importance_and_summary(client):
    metrics = client.get("/api/metrics").get_json()
    assert metrics["best_model"] == "xgboost"
    assert {m["model"] for m in metrics["models"]} >= {"logistic_regression", "random_forest", "xgboost", "lightgbm"}
    importance = client.get("/api/feature-importance").get_json()
    assert importance[0]["feature"] == "Contract"
    assert len(importance) == 19
    summary = client.get("/api/summary").get_json()
    assert sum(summary["risk_levels"].values()) == summary["customers"]
    assert sum(bin_["customers"] for bin_ in summary["probability_histogram"]) == summary["customers"]


def test_unknown_route_is_json_404(client):
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert "detail" in response.get_json()


@pytest.mark.skipif(not RAW_CSV.exists(), reason="dataset is not in data/raw/")
def test_the_kaggle_file_goes_through_batch_without_rejections(client):
    response = upload(client, RAW_CSV.read_bytes())
    assert response.status_code == 200
    body = response.get_json()
    assert body["summary"]["customers"] == 7043
    assert body["summary"]["rejected_rows"] == 0
    probabilities = [c["churn_probability"] for c in body["customers"]]
    assert probabilities == sorted(probabilities, reverse=True)

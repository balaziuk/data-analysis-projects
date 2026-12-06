"""Retention rules: each one fires on its own condition."""
import pytest

from src.recommend import MAX_RECOMMENDATIONS, recommend

CALM = {
    "Contract": "Two year",
    "InternetService": "DSL",
    "TechSupport": "Yes",
    "OnlineSecurity": "Yes",
    "MonthlyCharges": 50.0,
    "tenure": 40,
    "PaymentMethod": "Credit card (automatic)",
}


def codes(customer):
    return [r["code"] for r in recommend(customer, high_monthly_charges=90.0)]


def test_no_rule_fires_for_a_calm_customer():
    assert codes(CALM) == []


@pytest.mark.parametrize(
    "change, code",
    [
        ({"Contract": "Month-to-month"}, "offer_annual_contract"),
        ({"TechSupport": "No"}, "free_tech_support"),
        ({"MonthlyCharges": 90.01}, "review_pricing"),
        ({"OnlineSecurity": "No"}, "offer_online_security"),
        ({"tenure": 12}, "onboarding_call"),
        ({"PaymentMethod": "Electronic check"}, "switch_to_autopay"),
    ],
)
def test_each_rule_fires_alone(change, code):
    assert codes({**CALM, **change}) == [code]


def test_price_exactly_at_the_limit_is_not_high():
    assert codes({**CALM, "MonthlyCharges": 90.0}) == []


def test_internet_offers_are_not_made_without_internet():
    customer = {**CALM, "InternetService": "No", "TechSupport": "No internet service", "OnlineSecurity": "No internet service"}
    assert codes(customer) == []


def test_at_most_five_in_priority_order():
    customer = {
        "Contract": "Month-to-month",
        "InternetService": "Fiber optic",
        "TechSupport": "No",
        "OnlineSecurity": "No",
        "MonthlyCharges": 100.0,
        "tenure": 1,
        "PaymentMethod": "Electronic check",
    }
    result = codes(customer)
    assert len(result) == MAX_RECOMMENDATIONS
    assert result[:3] == ["offer_annual_contract", "free_tech_support", "review_pricing"]

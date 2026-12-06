"""Retention recommendations: simple rules on customer features, as in the course guide.

The first three rules come from the guide (contract, tech support, high charges). The
others cover features that notebooks 01 and 07 showed to matter. These are deliberately
rules, not model output: anyone can read and change them. They are suggestions to test,
because the data shows links with churn and does not prove that an offer will work.
"""
from __future__ import annotations

MAX_RECOMMENDATIONS = 5  # the guide also shows at most five
NEW_CUSTOMER_MONTHS = 12


def recommend(customer: dict, high_monthly_charges: float) -> list[dict[str, str]]:
    """Rules for one customer, most important first.

    ``high_monthly_charges`` is the 75th percentile of MonthlyCharges on the train part.
    """
    has_internet = customer["InternetService"] != "No"
    rules = [
        (
            customer["Contract"] == "Month-to-month",
            "offer_annual_contract",
            "Запропонувати річний контракт зі знижкою",
        ),
        (
            has_internet and customer["TechSupport"] == "No",
            "free_tech_support",
            "Надати безкоштовну технічну підтримку",
        ),
        (
            customer["MonthlyCharges"] > high_monthly_charges,
            "review_pricing",
            "Переглянути тариф: рахунок вищий, ніж у 75 % клієнтів",
        ),
        (
            has_internet and customer["OnlineSecurity"] == "No",
            "offer_online_security",
            "Запропонувати пробний період послуги онлайн-безпеки",
        ),
        (
            customer["tenure"] <= NEW_CUSTOMER_MONTHS,
            "onboarding_call",
            "Новий клієнт: зателефонувати й допомогти з налаштуванням послуг",
        ),
        (
            customer["PaymentMethod"] == "Electronic check",
            "switch_to_autopay",
            "Запропонувати перейти на автоматичну оплату",
        ),
    ]
    matched = [{"code": code, "text": text} for applies, code, text in rules if applies]
    return matched[:MAX_RECOMMENDATIONS]

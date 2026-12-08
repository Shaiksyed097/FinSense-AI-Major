"""Advanced financial intelligence integration tests."""

import pandas as pd
import pytest

from backend.genai.assistant import financial_assistant
from backend.genai.advanced_context import build_advanced_context


@pytest.fixture
def history():

    rows = []

    for index, month in enumerate(
        pd.period_range(
            "2024-12",
            periods=24,
            freq="M",
        )
    ):

        for day, merchant, category, amount in [

            (5, "Private Rent Merchant", "Rent & Housing", 8000),

            (12, "Private Subscription", "Subscriptions", 499),

            (15, "Private Grocery Merchant", "Groceries", 1500),

        ]:

            rows.append({

                "transaction_id": f"PRIVATE-{index}-{day}",

                "account_id": "PRIVATE-ACCOUNT",

                "transaction_date": str(
                    month.start_time.date()
                    + pd.Timedelta(days=day - 1)
                ),

                "transaction_type": "DEBIT",

                "category": category,

                "merchant": merchant,

                "amount": float(amount),

                "currency": "INR",
            })

    return pd.DataFrame(rows)


@pytest.mark.parametrize(
    "question,expected",
    [

        ("Show unusual transactions", "ANOMALY_ANALYSIS"),

        ("Analyze recurring payments", "RECURRING_ANALYSIS"),

        ("Forecast my expenses", "FORECAST_ANALYSIS"),
    ],
)
def test_advanced_intents(history, question, expected):

    result = financial_assistant(
        question,
        history,
        allow_external=False,
    )

    assert result["status"] == "SUCCESS"

    assert result["insight_type"] == expected

    assert result["supporting_facts"]

    assert result["response_source"] == "DETERMINISTIC"

    assert result["traces"] == []


def test_recurring_amount_accuracy(history):

    facts = build_advanced_context(
        "RECURRING_ANALYSIS",
        history,
    )

    registry = {
        fact.fact_id: fact.value
        for fact in facts
    }

    assert registry["recurring_active_patterns"] == 3

    assert registry["recurring_monthly_debits"] == pytest.approx(
        9999.0
    )


def test_forecast_amount_accuracy(history):

    facts = build_advanced_context(
        "FORECAST_ANALYSIS",
        history,
    )

    registry = {
        fact.fact_id: fact.value
        for fact in facts
    }

    assert registry["forecast_history_months"] == 24

    assert registry["forecast_month_1"] == pytest.approx(9999)

    assert registry["forecast_month_2"] == pytest.approx(9999)

    assert registry["forecast_month_3"] == pytest.approx(9999)

    assert registry["forecast_total"] == pytest.approx(29997)

    assert registry["forecast_holdout_mae"] == pytest.approx(0)


def test_anomaly_chronological_partition(history):

    facts = build_advanced_context(
        "ANOMALY_ANALYSIS",
        history,
    )

    registry = {
        fact.fact_id: fact.value
        for fact in facts
    }

    assert registry["anomaly_historical_count"] == 63

    assert registry["anomaly_reviewed_count"] == 9

    assert 0 <= registry["anomaly_flagged_rate"] <= 100


def test_advanced_context_privacy(history):

    for intent in [

        "ANOMALY_ANALYSIS",

        "RECURRING_ANALYSIS",

        "FORECAST_ANALYSIS",
    ]:

        facts = build_advanced_context(intent, history)

        serialized = str([
            fact.model_dump()
            for fact in facts
        ])

        assert "PRIVATE-ACCOUNT" not in serialized

        assert "Private Rent Merchant" not in serialized

        assert "Private Subscription" not in serialized

        assert "PRIVATE-0-5" not in serialized


@pytest.mark.parametrize(
    "question",
    [

        "Show unusual transactions",

        "Analyze recurring payments",

        "Forecast my expenses",
    ],
)
def test_insufficient_advanced_history(history, question):

    result = financial_assistant(
        question,
        history.head(3),
        allow_external=False,
    )

    assert result["insight_type"] == "INSUFFICIENT_DATA"

    assert result["supporting_facts"] == []

    assert result["traces"] == []

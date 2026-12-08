"""End-to-end budget and usage integration tests."""

import json

import pandas as pd
import pytest

from backend.genai.config import GenAISettings
from backend.genai.schemas import ProviderResult
from backend.genai.assistant import financial_assistant
from backend.genai.budget_manager import BudgetManager
from backend.genai.usage_store import UsageStore
from backend.genai.tracked_gateway import TrackedGateway


@pytest.fixture
def transactions():

    return pd.DataFrame([

        {
            "account_id": "TEST-ACCOUNT",
            "transaction_date": "2026-11-01",
            "transaction_type": "CREDIT",
            "category": "Salary & Income",
            "amount": 50000.0,
            "currency": "INR",
        },

        {
            "account_id": "TEST-ACCOUNT",
            "transaction_date": "2026-11-05",
            "transaction_type": "DEBIT",
            "category": "Rent & Housing",
            "amount": 10000.0,
            "currency": "INR",
        },
    ])


@pytest.fixture
def settings():

    return GenAISettings(

        enabled=True,

        groq_api_key="mock-groq-key",

        openrouter_api_key="mock-openrouter-key",

        primary_provider="groq",

        provider_order=("groq", "openrouter"),

        max_schema_retries=2,
    )


def test_budget_blocking_integration(
    tmp_path, transactions, settings, monkeypatch
):

    monkeypatch.setenv(
        "GENAI_BUDGET_ENABLED", "true"
    )

    path = tmp_path / "usage.db"

    store = UsageStore(path)

    budget = BudgetManager(
        path,
        daily_limit=100,
        user_limit=50,
    )

    calls = []

    def forbidden_gateway(*args, **kwargs):

        calls.append(True)

        raise AssertionError(
            "External provider should not be called"
        )

    tracked = TrackedGateway(

        user_id="test-user",

        store=store,

        gateway=forbidden_gateway,

        budget=budget,
    )

    result = financial_assistant(

        "Analyze my cash flow",

        transactions,

        allow_external=True,

        settings=settings,

        gateway=tracked,
    )

    assert calls == []

    assert result["response_source"] == "DETERMINISTIC"

    assert result["provider"] is None

    assert len(result["traces"]) == 1

    assert result["traces"][0]["status"] == "BUDGET_EXCEEDED"

    assert store.daily_summary()["attempts"] == 0

    assert budget.summary()["charged_tokens"] == 0


def test_retry_usage_and_budget_accounting(
    tmp_path, transactions, settings, monkeypatch
):

    monkeypatch.setenv(
        "GENAI_BUDGET_ENABLED", "true"
    )

    path = tmp_path / "usage.db"

    store = UsageStore(path)

    budget = BudgetManager(

        path,

        daily_limit=50000,

        user_limit=20000,
    )

    calls = []

    def mock_gateway(
        provider, system_prompt, user_prompt, settings
    ):

        calls.append(provider)

        if len(calls) == 1:

            content = '{"invalid": true}'

        else:

            content = json.dumps({

                "insight_type": "CASH_FLOW",

                "fact_ids": [
                    "total_credit",
                    "total_debit",
                    "net_cash_flow",
                    "surplus_rate",
                ],

                "actions": [
                    "TRACK_MONTHLY_CASH_FLOW"
                ],
            })

        return ProviderResult(

            provider=provider,

            model=settings.get_model(provider),

            content=content,

            latency_seconds=0.01,

            input_tokens=500,

            output_tokens=100,

            total_tokens=600,
        )

    tracked = TrackedGateway(

        user_id="test-user",

        store=store,

        gateway=mock_gateway,

        budget=budget,
    )

    result = financial_assistant(

        "Analyze my cash flow",

        transactions,

        allow_external=True,

        settings=settings,

        gateway=tracked,
    )

    assert result["response_source"] == "GENAI_GROUNDED"

    assert calls == ["groq", "groq"]

    assert result["reported_total_tokens"] == 1200

    assert store.daily_summary(
        "test-user"
    )["total_tokens"] == 1200

    assert budget.summary(
        "test-user"
    )["charged_tokens"] == 1200

    assert store.daily_summary()["attempts"] == 2


def test_no_consent_no_budget_consumption(
    tmp_path, transactions, settings, monkeypatch
):

    monkeypatch.setenv(
        "GENAI_BUDGET_ENABLED", "true"
    )

    path = tmp_path / "usage.db"

    store = UsageStore(path)

    budget = BudgetManager(
        path,
        daily_limit=50000,
        user_limit=20000,
    )

    def forbidden_gateway(*args, **kwargs):

        pytest.fail("External processing not permitted")

    tracked = TrackedGateway(

        user_id="test-user",

        store=store,

        gateway=forbidden_gateway,

        budget=budget,
    )

    result = financial_assistant(

        "Analyze my cash flow",

        transactions,

        allow_external=False,

        settings=settings,

        gateway=tracked,
    )

    assert result["response_source"] == "DETERMINISTIC"

    assert result["traces"] == []

    assert store.daily_summary()["attempts"] == 0

    assert budget.summary()["charged_tokens"] == 0

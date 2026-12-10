"""Automated frontend regression tests for FinSense AI."""

import time
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from streamlit.testing.v1 import AppTest

from frontend.api_client import APIClient, APIError
from frontend.views.analytics import money, percentage


ROOT = Path(__file__).resolve().parents[1]
APP_PATH = ROOT / "frontend" / "app.py"

USER = {
    "id": "test-user",
    "full_name": "Frontend Test User",
    "email": "frontend@example.com",
    "role": "USER",
    "is_active": True,
}

ACCOUNT = {
    "id": "test-account",
    "name": "Test Savings",
    "account_type": "SAVINGS",
    "currency": "INR",
    "is_active": True,
}

HEALTH = {
    "status": "HEALTHY",
    "version": "2.0.0",
    "database_connected": True,
    "classical_metadata_available": True,
    "transformer_weights_available": True,
    "calibration_config_available": True,
    "num_categories": 20,
}

SUMMARY = {
    "status": "SUCCESS",
    "transaction_count": 14,
    "review_required_count": 1,
    "summary": {
        "total_credit": 45899.0,
        "total_debit": 30199.0,
        "net_cash_flow": 15700.0,
        "salary_and_income": 45000.0,
        "cash_flow_surplus_rate": 34.21,
        "monthly_cash_flow": [],
        "category_debits": [],
    },
}


@pytest.fixture(autouse=True)
def block_real_network(monkeypatch):

    def blocked(*args, **kwargs):
        raise AssertionError(
            "Unexpected real HTTP request in frontend test"
        )

    monkeypatch.setattr(requests, "request", blocked)


@pytest.fixture
def mocked_api(monkeypatch):

    methods = {
        "me": Mock(return_value=USER.copy()),
        "accounts": Mock(return_value=[ACCOUNT.copy()]),
        "health": Mock(return_value=HEALTH.copy()),
        "summary": Mock(return_value=SUMMARY),
        "transactions": Mock(return_value={
            "total": 0,
            "transactions": [],
        }),
        "login": Mock(return_value={
            "access_token": "test-token",
            "expires_in": 1800,
            "user": USER.copy(),
        }),
    }

    for name, mock in methods.items():
        monkeypatch.setattr(APIClient, name, mock)

    return methods


def make_app(authenticated=False, role="USER"):

    app = AppTest.from_file(
        str(APP_PATH),
        default_timeout=30,
    )

    if authenticated:

        app.session_state["access_token"] = "test-token"

        app.session_state["current_user"] = {
            **USER,
            "role": role,
        }

        app.session_state["token_expires_at"] = (
            time.time() + 1800
        )

    return app


def find_button(app, label):

    return next(
        button
        for button in app.button
        if button.label == label
    )


# Currency and percentage formatting

@pytest.mark.parametrize(
    "value, expected",
    [
        (45899, "\u20b945,899.00"),
        (0, "\u20b90.00"),
        (1234.5, "\u20b91,234.50"),
        (None, "Unavailable"),
    ],
)
def test_currency_formatting(value, expected):

    assert money(value) == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (34.21, "34.21%"),
        (0, "0.00%"),
        (None, "Unavailable"),
    ],
)
def test_percentage_formatting(value, expected):

    assert percentage(value) == expected


# REST API client

def test_authorization_header(monkeypatch):

    response = Mock()
    response.status_code = 200
    response.json.return_value = {"status": "OK"}

    request = Mock(return_value=response)

    monkeypatch.setattr(requests, "request", request)

    result = APIClient(token="test-token").me()

    assert result["status"] == "OK"

    kwargs = request.call_args.kwargs

    assert kwargs["headers"]["Authorization"] == (
        "Bearer test-token"
    )

    assert kwargs["allow_redirects"] is False


def test_anonymous_request_has_no_token(monkeypatch):

    response = Mock()
    response.status_code = 200
    response.json.return_value = HEALTH

    request = Mock(return_value=response)

    monkeypatch.setattr(requests, "request", request)

    APIClient().health()

    assert "Authorization" not in (
        request.call_args.kwargs["headers"]
    )


@pytest.mark.parametrize(
    "exception, expected",
    [
        (requests.Timeout, "too long"),
        (requests.ConnectionError, "Cannot connect"),
        (requests.RequestException, "Unable to complete"),
    ],
)
def test_network_error_handling(
    monkeypatch, exception, expected
):

    monkeypatch.setattr(
        requests,
        "request",
        Mock(side_effect=exception),
    )

    with pytest.raises(APIError, match=expected):

        APIClient().health()


@pytest.mark.parametrize("status", [401, 403, 409, 422, 500])
def test_http_error_handling(monkeypatch, status):

    response = Mock()
    response.status_code = status
    response.headers = {"X-Request-ID": "test-request"}

    response.json.return_value = {
        "error": {"message": "Test API error"}
    }

    monkeypatch.setattr(
        requests,
        "request",
        Mock(return_value=response),
    )

    with pytest.raises(APIError) as error:

        APIClient().me()

    assert error.value.status_code == status
    assert error.value.request_id == "test-request"
    assert str(error.value) == "Test API error"


def test_invalid_json_response(monkeypatch):

    response = Mock()
    response.status_code = 200
    response.headers = {}
    response.json.side_effect = ValueError("Invalid JSON")

    monkeypatch.setattr(
        requests,
        "request",
        Mock(return_value=response),
    )

    with pytest.raises(APIError, match="invalid response"):

        APIClient().health()


# Authentication interface

def test_anonymous_login_screen():

    app = make_app().run()

    assert not app.exception

    assert any(
        title.value == "FinSense AI 2.0"
        for title in app.title
    )

    assert find_button(app, "Sign In")

    assert not app.sidebar.radio


def test_empty_login_validation():

    app = make_app().run()

    find_button(app, "Sign In").click().run()

    assert not app.exception

    assert any(
        "Enter your email and password" in warning.value
        for warning in app.warning
    )


def test_successful_login(mocked_api):

    app = make_app().run()

    app.text_input[0].set_value("frontend@example.com")
    app.text_input[1].set_value("TestPassword123!")

    find_button(app, "Sign In").click().run()

    assert not app.exception

    assert app.session_state["access_token"] == "test-token"

    mocked_api["login"].assert_called_once_with(
        email="frontend@example.com",
        password="TestPassword123!",
    )

    assert any(
        title.value == "Financial Dashboard"
        for title in app.title
    )


def test_invalid_login(mocked_api):

    mocked_api["login"].side_effect = APIError(
        "Invalid credentials",
        status_code=401,
    )

    app = make_app().run()

    app.text_input[0].set_value("frontend@example.com")
    app.text_input[1].set_value("WrongPassword123!")

    find_button(app, "Sign In").click().run()

    assert not app.exception

    assert any(
        "Invalid credentials" in error.value
        for error in app.error
    )

    assert app.session_state["access_token"] is None


def test_expired_session():

    app = make_app(authenticated=True)

    app.session_state["token_expires_at"] = (
        time.time() - 10
    )

    app.run()

    assert not app.exception

    assert app.session_state["access_token"] is None

    assert find_button(app, "Sign In")


def test_logout(mocked_api):

    app = make_app(authenticated=True).run()

    find_button(app, "Sign Out").click().run()

    assert not app.exception

    assert app.session_state["access_token"] is None

    assert find_button(app, "Sign In")


# Dashboard and authorization

def test_financial_dashboard(mocked_api):

    app = make_app(authenticated=True).run()

    assert not app.exception

    metrics = {
        metric.label: metric.value
        for metric in app.metric
    }

    assert metrics["Total Credits"] == "\u20b945,899.00"
    assert metrics["Total Debits"] == "\u20b930,199.00"
    assert metrics["Net Cash Flow"] == "\u20b915,700.00"
    assert metrics["Cash Flow Surplus Rate"] == "34.21%"
    assert metrics["Transactions"] == "14"

    mocked_api["summary"].assert_called_with("test-account")


def test_singular_review_warning(mocked_api):

    app = make_app(authenticated=True).run()

    assert not app.exception

    assert any(
        "1 transaction requires classification review"
        in warning.value
        for warning in app.warning
    )


def test_no_active_accounts(mocked_api):

    mocked_api["accounts"].return_value = []

    app = make_app(authenticated=True).run()

    assert not app.exception

    assert any(
        "No active financial accounts" in warning.value
        for warning in app.warning
    )

    mocked_api["summary"].assert_not_called()


def test_normal_user_admin_hidden(mocked_api):

    app = make_app(authenticated=True).run()

    assert not app.exception

    assert "Admin" not in app.sidebar.radio[0].options


def test_admin_navigation_visible(mocked_api):

    mocked_api["me"].return_value = {
        **USER,
        "role": "ADMIN",
    }

    app = make_app(
        authenticated=True,
        role="ADMIN",
    ).run()

    assert not app.exception

    assert "Admin" in app.sidebar.radio[0].options


def test_backend_unavailable(mocked_api):

    mocked_api["me"].side_effect = APIError(
        "Cannot connect to the FinSense backend."
    )

    app = make_app(authenticated=True).run()

    assert not app.exception

    assert any(
        "Cannot connect" in error.value
        for error in app.error
    )


def test_backend_rejects_expired_token(mocked_api):

    mocked_api["me"].side_effect = APIError(
        "Token expired",
        status_code=401,
    )

    app = make_app(authenticated=True).run()

    assert not app.exception

    assert app.session_state["access_token"] is None

    assert any(
        "session has expired" in warning.value
        for warning in app.warning
    )


# Extended frontend workspace regression tests

from copy import deepcopy
import json


def open_workspace(page, role="USER"):
    app = make_app(authenticated=True, role=role).run()
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    return app


def metric_values(app):
    return {item.label: item.value for item in app.metric}


def test_monthly_cash_flow_chart(mocked_api):

    result = deepcopy(SUMMARY)

    result["summary"]["monthly_cash_flow"] = [{
        "month": "2026-11",
        "credit": 45899,
        "debit": 30199,
        "net_cash_flow": 15700,
    }]

    mocked_api["summary"].return_value = result

    app = make_app(authenticated=True).run()

    assert not app.exception

    charts = app.get("plotly_chart")
    assert len(charts) == 1

    spec = json.loads(charts[0].proto.spec)

    assert spec["layout"]["xaxis"]["type"] == "category"
    assert spec["layout"]["barmode"] == "group"
    assert len(spec["data"]) == 3


def test_category_distribution_charts(mocked_api):

    result = deepcopy(SUMMARY)

    result["summary"]["category_debits"] = [{
        "category": "Food & Dining",
        "amount": 30199,
        "percentage": 100.0,
    }]

    mocked_api["summary"].return_value = result

    app = make_app(authenticated=True).run()

    assert not app.exception
    assert len(app.get("plotly_chart")) == 2


def test_recent_transaction_table(mocked_api):

    mocked_api["transactions"].return_value = {
        "total": 1,
        "transactions": [{
            "transaction_date": "2026-11-15",
            "transaction_text": "SWIGGY FOOD PAYMENT",
            "category": "Food & Dining",
            "amount": 450,
            "transaction_type": "DEBIT",
            "classification_status": "CLASSIFIED",
        }],
    }

    app = make_app(authenticated=True).run()

    assert not app.exception

    mocked_api["transactions"].assert_called_with(
        "test-account", offset=0, limit=10
    )

    assert any(
        "Description" in table.value.columns
        for table in app.dataframe
    )


def test_account_switching(mocked_api):

    mocked_api["accounts"].return_value = [
        ACCOUNT.copy(),
        {
            **ACCOUNT,
            "id": "second-account",
            "name": "Second Savings",
        },
    ]

    app = make_app(authenticated=True).run()

    app.selectbox(
        key="dashboard_account_selector"
    ).set_value("second-account").run()

    assert not app.exception

    assert app.session_state["selected_account_id"] == (
        "second-account"
    )

    mocked_api["summary"].assert_called_with(
        "second-account"
    )


def test_statement_workspace(mocked_api, monkeypatch):

    history = Mock(return_value=[])

    monkeypatch.setattr(APIClient, "statements", history)

    app = open_workspace("Statements")

    assert find_button(app, "Process Statement")

    history.assert_called_with("test-account")

    assert any(
        "No statements imported" in item.value
        for item in app.info
    )


def test_statement_missing_file(mocked_api, monkeypatch):

    monkeypatch.setattr(
        APIClient, "statements", Mock(return_value=[])
    )

    upload = Mock()
    monkeypatch.setattr(APIClient, "upload_statement", upload)

    app = open_workspace("Statements")

    find_button(app, "Process Statement").click().run()

    assert not app.exception

    assert any(
        "Select a statement file first" in item.value
        for item in app.warning
    )

    upload.assert_not_called()


@pytest.fixture
def nlp_api(mocked_api, monkeypatch):

    monkeypatch.setattr(
        APIClient,
        "models",
        Mock(return_value={
            "primary_model": "Linear SVM",
            "secondary_model": "DistilBERT",
            "num_categories": 20,
        }),
    )

    prediction = Mock(return_value={
        "category": "Food & Dining",
        "suggested_category": "Food & Dining",
        "confidence": 0.98,
        "status": "CLASSIFIED",
        "primary_model": "Linear SVM",
        "model_version": "2.0.0",
        "top_3": [],
    })

    monkeypatch.setattr(APIClient, "predict", prediction)

    return prediction


def test_nlp_live_prediction(nlp_api):

    app = open_workspace("NLP Lab")

    app.text_area[0].set_value("SWIGGY FOOD PAYMENT")

    find_button(app, "Run Analysis").click().run()

    assert not app.exception

    assert metric_values(app)["Assigned Category"] == (
        "Food & Dining"
    )

    assert metric_values(app)["Model Confidence"] == "98.00%"

    nlp_api.assert_called_once()


def test_nlp_review_required(nlp_api):

    nlp_api.return_value = {
        "category": "Unknown",
        "suggested_category": "Transfers",
        "confidence": 0.35,
        "status": "NEEDS_REVIEW",
        "review_reasons": ["LOW_CONFIDENCE"],
    }

    app = open_workspace("NLP Lab")

    app.text_area[0].set_value("UPI PAYMENT")

    find_button(app, "Run Analysis").click().run()

    assert not app.exception

    assert metric_values(app)["Assigned Category"] == "Unknown"

    assert any(
        "Manual review required" in item.value
        for item in app.warning
    )


@pytest.mark.parametrize("consent", [False, True])
def test_assistant_processing_consent(
    mocked_api, monkeypatch, consent
):

    assistant = Mock(return_value={
        "status": "SUCCESS",
        "response_source": "DETERMINISTIC",
        "insight_type": "SUMMARY",
        "answer": "Synthetic financial summary.",
        "supporting_facts": [],
        "traces": [],
    })

    monkeypatch.setattr(APIClient, "assistant", assistant)

    spelling = Mock(
        side_effect=lambda text, **kwargs: {
            "original_text": text,
            "corrected_text": text,
            "was_corrected": False,
            "engine": "LOCAL_SPELLCHECK",
            "status": "LOCAL_CORRECTION",
        }
    )

    monkeypatch.setattr(APIClient, "spellcheck", spelling)

    app = open_workspace("AI Assistant")

    checkbox = app.checkbox(
        key="assistant_consent_test-account"
    )

    assert checkbox.value is False

    checkbox.set_value(consent).run()

    question = app.text_area[0].value.strip()

    find_button(
        app, "Ask Financial Assistant"
    ).click().run()

    assert not app.exception

    spelling.assert_called_once_with(
        question,
        mode="general",
        allow_external=False,
    )

    assistant.assert_called_once_with(
        account_id="test-account",
        question=question,
        allow_external=consent,
    )

    assert metric_values(app)["External Provider"] == "Not used"


def test_personal_usage_dashboard(mocked_api, monkeypatch):

    usage = {
        "date_utc": "2026-12-09",
        "attempts": 2,
        "provider_response_attempts": 1,
        "failed_provider_attempts": 1,
        "unknown_usage_attempts": 1,
        "input_tokens": 600,
        "output_tokens": 400,
        "total_tokens": 1000,
    }

    budget = {
        "date_utc": "2026-12-09",
        "limit": 100000,
        "charged_tokens": 2000,
        "remaining_tokens": 98000,
    }

    monkeypatch.setattr(
        APIClient,
        "usage",
        Mock(return_value={
            "usage": usage,
            "budget": budget,
        }),
    )

    app = open_workspace("Usage & Budget")

    metrics = metric_values(app)

    assert metrics["Provider Attempts"] == "2"
    assert metrics["Reported Total Tokens"] == "1,000"
    assert metrics["Remaining Tokens"] == "98,000"


def test_admin_system_health(mocked_api, monkeypatch):

    mocked_api["me"].return_value = {
        **USER, "role": "ADMIN"
    }

    monkeypatch.setattr(
        APIClient,
        "admin_usage",
        Mock(return_value={"scope": "TEST"}),
    )

    monkeypatch.setattr(
        APIClient,
        "admin_budget",
        Mock(return_value={"scope": "TEST"}),
    )

    app = open_workspace("Admin", role="ADMIN")

    app.radio(
        key="admin_workspace_section"
    ).set_value("System Health").run()

    assert not app.exception

    metrics = metric_values(app)

    assert metrics["Backend Status"] == "HEALTHY"
    assert metrics["Transaction Categories"] == "20"


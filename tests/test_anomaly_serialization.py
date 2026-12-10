"""Regression tests for anomaly detection JSON safety."""

import json
import numpy as np
import pandas as pd
import pytest

from fastapi.encoders import jsonable_encoder
from backend.anomaly.detector import FinancialAnomalyDetector


@pytest.fixture(scope="module")
def fitted_detector():

    history = pd.DataFrame([
        {
            "transaction_id": f"HIST-{i}",
            "account_id": "QA-ACCOUNT",
            "transaction_date": (
                pd.Timestamp("2025-01-01")
                + pd.Timedelta(days=i)
            ),
            "merchant": "swiggy",
            "category": "Food & Dining",
            "amount": 300.0 + (i % 10) * 20,
            "transaction_type": "DEBIT",
        }
        for i in range(60)
    ])

    return FinancialAnomalyDetector().fit(history)


def predict_merchant(detector, merchant):

    recent = pd.DataFrame([{
        "transaction_id": "RECENT-001",
        "account_id": "QA-ACCOUNT",
        "transaction_date": "2025-05-01",
        "merchant": merchant,
        "category": "Food & Dining",
        "amount": 500.0,
        "transaction_type": "DEBIT",
    }])

    return detector.predict(recent)[0]


@pytest.mark.parametrize(
    "merchant",
    [None, np.nan, pd.NA, "", "   "],
)
def test_missing_merchant_json_safe(
    fitted_detector, merchant
):

    result = predict_merchant(
        fitted_detector, merchant
    )

    assert result["merchant"] is None
    assert "UNKNOWN_MERCHANT" in result["reasons"]
    assert "UNFAMILIAR_MERCHANT" not in result["reasons"]
    assert result["is_flagged"] is True

    json.dumps(
        jsonable_encoder(result),
        allow_nan=False,
    )


def test_unfamiliar_merchant(fitted_detector):

    result = predict_merchant(
        fitted_detector, "new_merchant"
    )

    assert result["merchant"] == "new_merchant"
    assert "UNFAMILIAR_MERCHANT" in result["reasons"]
    assert "UNKNOWN_MERCHANT" not in result["reasons"]


def test_known_merchant(fitted_detector):

    result = predict_merchant(
        fitted_detector, "swiggy"
    )

    assert result["merchant"] == "swiggy"
    assert "UNKNOWN_MERCHANT" not in result["reasons"]
    assert "UNFAMILIAR_MERCHANT" not in result["reasons"]

    json.dumps(
        jsonable_encoder(result),
        allow_nan=False,
    )

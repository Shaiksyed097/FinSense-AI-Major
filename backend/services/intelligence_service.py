"""Account-scoped financial intelligence services."""

import pandas as pd

from backend.services.financial_data_service import (
    load_financial_dataframe,
)

from backend.analytics.financial_summary import (
    financial_summary,
)

from backend.anomaly.detector import (
    FinancialAnomalyDetector,
)

from backend.recurring.detector import (
    detect_recurring_transactions,
)

from backend.forecasting.forecaster import (
    forecast_expenses,
)


def get_financial_summary(
    session,
    user_id,
    account_id,
    start_date=None,
    end_date=None,
):

    df = load_financial_dataframe(
        session,
        user_id,
        account_id,
        start_date=start_date,
        end_date=end_date,
    )

    if df.empty:

        return {
            "status": "INSUFFICIENT_DATA",
            "transaction_count": 0,
            "summary": None,
        }

    return {
        "status": "SUCCESS",
        "transaction_count": len(df),
        "summary": financial_summary(df),
        "review_required_count": int(
            df["classification_status"]
            .eq("NEEDS_REVIEW")
            .sum()
        ),
    }


def get_anomaly_analysis(
    session,
    user_id,
    account_id,
    recent_months=3,
):

    df = load_financial_dataframe(
        session,
        user_id,
        account_id,
    )

    if df.empty:

        return {
            "status": "INSUFFICIENT_HISTORY",
            "reason": "No transactions available",
        }

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"]
    )

    latest_month = (
        df["transaction_date"].max().to_period("M")
    )

    cutoff = (
        latest_month - (recent_months - 1)
    ).start_time

    history = df[
        df["transaction_date"] < cutoff
    ].copy()

    recent = df[
        df["transaction_date"] >= cutoff
    ].copy()

    historical_debits = history[
        history["transaction_type"] == "DEBIT"
    ]

    recent_debits = recent[
        recent["transaction_type"] == "DEBIT"
    ]

    if len(historical_debits) < 50 or recent_debits.empty:

        return {
            "status": "INSUFFICIENT_HISTORY",
            "historical_debit_count": len(historical_debits),
            "recent_debit_count": len(recent_debits),
            "minimum_historical_debits": 50,
        }

    detector = FinancialAnomalyDetector(
        contamination=0.02
    )

    detector.fit(history)

    predictions = detector.predict(recent)

    flagged = [
        item for item in predictions
        if item["is_flagged"]
    ]

    flagged.sort(
        key=lambda item: item["anomaly_score"],
        reverse=True,
    )

    return {
        "status": "SUCCESS",
        "cutoff_date": cutoff.date().isoformat(),
        "historical_debit_count": len(historical_debits),
        "evaluated_transactions": len(predictions),
        "flagged_count": len(flagged),
        "flagged_transactions": flagged,
        "limitations": [
            "Unusual transactions are not confirmed fraud.",
            "Results depend on available historical data.",
            "Flagged transactions require human review.",
        ],
    }


def get_recurring_analysis(
    session,
    user_id,
    account_id,
):

    df = load_financial_dataframe(
        session,
        user_id,
        account_id,
    )

    if df.empty:

        return {
            "status": "INSUFFICIENT_HISTORY",
            "patterns": [],
        }

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"]
    )

    df = df.dropna(subset=["merchant"])

    df = df[
        df["merchant"].astype(str).str.strip().ne("")
    ]

    months = df[
        "transaction_date"
    ].dt.to_period("M").nunique()

    if months < 3:

        return {
            "status": "INSUFFICIENT_HISTORY",
            "observed_months": int(months),
            "minimum_months": 3,
            "patterns": [],
        }

    patterns = detect_recurring_transactions(df)

    return {
        "status": "SUCCESS",
        "observed_months": int(months),
        "pattern_count": len(patterns),
        "patterns": patterns,
        "limitations": [
            "Recurring patterns are inferred from history.",
            "Estimated payment dates are not guarantees.",
        ],
    }


def get_expense_forecast(
    session,
    user_id,
    account_id,
    horizon=3,
):

    df = load_financial_dataframe(
        session,
        user_id,
        account_id,
    )

    if df.empty:

        return {
            "status": "INSUFFICIENT_HISTORY",
            "historical_months": 0,
        }

    return forecast_expenses(
        df,
        horizon=horizon,
    )

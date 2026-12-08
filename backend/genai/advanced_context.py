"""Aggregate financial intelligence facts for grounded GenAI."""

import pandas as pd

from backend.genai.schemas import FinancialFact
from backend.anomaly.detector import FinancialAnomalyDetector
from backend.recurring.detector import detect_recurring_transactions
from backend.forecasting.forecaster import forecast_expenses


ADVANCED_INTENTS = {
    "ANOMALY_ANALYSIS",
    "RECURRING_ANALYSIS",
    "FORECAST_ANALYSIS",
}


def build_advanced_context(intent, transactions):

    if intent not in ADVANCED_INTENTS:
        return []

    if transactions.empty:
        return []

    df = transactions.copy()

    required = {
        "account_id",
        "transaction_date",
        "transaction_type",
        "category",
        "amount",
    }

    if not required.issubset(df.columns):
        return []

    if df["account_id"].isna().any():
        raise ValueError("Missing account identifier")

    if df["account_id"].nunique() != 1:
        raise ValueError("Analyze one account at a time")

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="raise",
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="raise",
    )

    facts = []

    def add(fact_id, label, value, unit, group):

        facts.append(FinancialFact(

            fact_id=fact_id,

            label=label,

            value=float(value),

            unit=unit,

            group=group,
        ))

    if intent == "ANOMALY_ANALYSIS":

        if not {"merchant", "transaction_id"}.issubset(df.columns):
            return []

        # Analyze only debit transactions.
        debits = df[
            df["transaction_type"] == "DEBIT"
        ].copy()

        if debits.empty:
            return []

        # Use the latest three observed calendar months
        # for evaluation, with earlier records for training.

        latest_month = (
            debits["transaction_date"].max().to_period("M")
        )

        cutoff = (latest_month - 2).start_time

        historical = debits[
            debits["transaction_date"] < cutoff
        ]

        recent = debits[
            debits["transaction_date"] >= cutoff
        ]

        if len(historical) < 50 or recent.empty:
            return []

        detector = FinancialAnomalyDetector()

        detector.fit(historical)

        results = detector.predict(recent)

        flagged = [
            item for item in results
            if item["is_flagged"]
        ]

        add(
            "anomaly_reviewed_count",
            "Debits evaluated in the latest three observed months",
            len(results),
            "COUNT",
            "anomaly",
        )

        add(
            "anomaly_flagged_count",
            "Unusual debits recommended for review",
            len(flagged),
            "COUNT",
            "anomaly",
        )

        add(
            "anomaly_flagged_amount",
            "Total amount of flagged debits",
            sum(item["amount"] for item in flagged),
            "INR",
            "anomaly",
        )

        add(
            "anomaly_flagged_rate",
            "Percentage of evaluated debits flagged",
            len(flagged) / len(results) * 100,
            "PERCENT",
            "anomaly",
        )

        add(
            "anomaly_historical_count",
            "Historical debits used to fit detector",
            len(historical),
            "COUNT",
            "anomaly",
        )

    elif intent == "RECURRING_ANALYSIS":

        if not {"merchant", "transaction_id"}.issubset(df.columns):
            return []

        if df["transaction_date"].dt.to_period("M").nunique() < 3:
            return []

        results = detect_recurring_transactions(df)

        debits = [
            item for item in results
            if item["transaction_type"] == "DEBIT"
        ]

        credits = [
            item for item in results
            if item["transaction_type"] == "CREDIT"
        ]

        # Exclude patterns whose expected next payment
        # precedes the latest observed statement date.

        latest_date = df["transaction_date"].max().normalize()

        active_debits = [
            item for item in debits
            if pd.Timestamp(
                item["estimated_next_payment"]
            ) >= latest_date
        ]

        fixed = [
            item for item in active_debits
            if item["payment_type"] == "FIXED_AMOUNT"
        ]

        variable = [
            item for item in active_debits
            if item["payment_type"] == "VARIABLE_AMOUNT"
        ]

        add(
            "recurring_debit_patterns",
            "Detected historical monthly debit patterns",
            len(debits),
            "COUNT",
            "recurring",
        )

        add(
            "recurring_active_patterns",
            "Monthly debit patterns not overdue at statement end",
            len(active_debits),
            "COUNT",
            "recurring",
        )

        add(
            "recurring_credit_patterns",
            "Detected historical monthly credit patterns",
            len(credits),
            "COUNT",
            "recurring",
        )

        add(
            "recurring_fixed_patterns",
            "Active fixed-amount debit patterns",
            len(fixed),
            "COUNT",
            "recurring",
        )

        add(
            "recurring_variable_patterns",
            "Active variable-amount debit patterns",
            len(variable),
            "COUNT",
            "recurring",
        )

        add(
            "recurring_monthly_debits",
            "Estimated typical monthly recurring debits",
            sum(item["typical_amount"] for item in active_debits),
            "INR",
            "recurring",
        )

        add(
            "recurring_fixed_amount",
            "Typical monthly fixed recurring debits",
            sum(item["typical_amount"] for item in fixed),
            "INR",
            "recurring",
        )

        add(
            "recurring_variable_amount",
            "Typical monthly variable recurring debits",
            sum(item["typical_amount"] for item in variable),
            "INR",
            "recurring",
        )

    elif intent == "FORECAST_ANALYSIS":

        result = forecast_expenses(df, horizon=3)

        if result["status"] != "FORECAST_AVAILABLE":
            return []

        for index, item in enumerate(result["forecast"]):

            add(
                f"forecast_month_{index + 1}",
                f"Estimated total debits for {item['month']}",
                item["predicted_debits"],
                "INR",
                "forecast",
            )

        add(
            "forecast_total",
            "Estimated total debits over three forecast months",
            sum(
                item["predicted_debits"]
                for item in result["forecast"]
            ),
            "INR",
            "forecast",
        )

        add(
            "forecast_holdout_mae",
            "Historical one-month-ahead mean absolute error",
            result["holdout_mae"],
            "INR",
            "forecast",
        )

        add(
            "forecast_history_months",
            "Historical months available",
            result["historical_months"],
            "COUNT",
            "forecast",
        )

    return facts

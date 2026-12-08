"""Detect monthly recurring financial transactions."""

import numpy as np
import pandas as pd


def detect_recurring_transactions(transactions):

    df = transactions.copy()

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="raise",
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="raise",
    )

    if df["account_id"].nunique() > 1:
        raise ValueError("Analyze one account at a time")

    results = []

    group_columns = [
        "merchant",
        "category",
        "transaction_type",
    ]

    for keys, group in df.groupby(group_columns):

        merchant, category, direction = keys

        group = group.sort_values(
            "transaction_date"
        ).copy()

        if len(group) < 3:
            continue

        group["month"] = (
            group["transaction_date"]
            .dt.to_period("M")
        )

        monthly_counts = group.groupby("month").size()

        single_payment_ratio = float(
            (monthly_counts == 1).mean()
        )

        if single_payment_ratio < 0.80:
            continue

        dates = group["transaction_date"]

        intervals = (
            dates.diff().dt.days.dropna().to_numpy()
        )

        monthly_interval_ratio = float(
            ((intervals >= 25) & (intervals <= 35)).mean()
        )

        if monthly_interval_ratio < 0.75:
            continue

        median_amount = float(
            group["amount"].median()
        )

        mean_amount = float(
            group["amount"].mean()
        )

        amount_cv = (
            float(group["amount"].std(ddof=0))
            / mean_amount
            if mean_amount > 0 else 0
        )

        if amount_cv > 0.60:
            continue

        last_date = dates.iloc[-1]

        next_expected = (
            last_date + pd.DateOffset(months=1)
        )

        results.append({
            "merchant": merchant,
            "category": category,
            "transaction_type": direction,
            "frequency": "MONTHLY",
            "occurrences": len(group),
            "typical_amount": round(median_amount, 2),
            "amount_variability": round(amount_cv, 4),
            "payment_type": (
                "FIXED_AMOUNT"
                if amount_cv <= 0.10
                else "VARIABLE_AMOUNT"
            ),
            "regularity_score": round(
                monthly_interval_ratio, 4
            ),
            "last_payment": last_date.strftime("%Y-%m-%d"),
            "estimated_next_payment": (
                next_expected.strftime("%Y-%m-%d")
            ),
            "transaction_ids": (
                group["transaction_id"].tolist()
            ),
        })

    return sorted(
        results,
        key=lambda item: item["typical_amount"],
        reverse=True,
    )

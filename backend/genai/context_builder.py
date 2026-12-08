"""Build privacy-minimized financial facts."""

import numpy as np
import pandas as pd

from backend.analytics.financial_summary import (
    financial_summary,
)

from backend.config.categories import CATEGORY_NAMES

from backend.genai.schemas import FinancialFact


def build_financial_context(transactions):

    if transactions.empty:
        return []

    amounts = pd.to_numeric(
        transactions["amount"],
        errors="raise",
    )

    if not np.isfinite(amounts).all():
        raise ValueError("Non-finite financial amounts")

    if transactions["category"].isna().any():
        raise ValueError("Missing category")

    if transactions["transaction_date"].isna().any():
        raise ValueError("Missing transaction date")

    if "account_id" in transactions.columns:

        if transactions["account_id"].isna().any():
            raise ValueError("Missing account identifier")

        if transactions["account_id"].nunique() != 1:
            raise ValueError("One account required")

    allowed_categories = set(CATEGORY_NAMES) | {
        "Unknown"
    }

    if not transactions["category"].isin(
        allowed_categories
    ).all():
        raise ValueError("Unsupported financial category")

    summary = financial_summary(transactions)

    facts = []

    def add(fact_id, label, value, unit, group):

        if value is not None:

            facts.append(
                FinancialFact(
                    fact_id=fact_id,
                    label=label,
                    value=float(value),
                    unit=unit,
                    group=group,
                )
            )

    add(
        "transaction_count",
        "Total transactions",
        summary["transaction_count"],
        "COUNT",
        "summary",
    )

    add(
        "total_income",
        "Salary and income credits",
        summary["salary_and_income"],
        "INR",
        "income",
    )

    add(
        "total_credit",
        "Total account credits",
        summary["total_credit"],
        "INR",
        "cash_flow",
    )

    add(
        "total_debit",
        "Total account debits",
        summary["total_debit"],
        "INR",
        "cash_flow",
    )

    add(
        "net_cash_flow",
        "Net cash flow",
        summary["net_cash_flow"],
        "INR",
        "cash_flow",
    )

    add(
        "surplus_rate",
        "Cash flow surplus rate",
        summary["cash_flow_surplus_rate"],
        "PERCENT",
        "cash_flow",
    )

    for index, item in enumerate(
        summary["category_debits"]
    ):

        category = item["category"]

        add(
            f"category_{index}_amount",
            f"{category} debits",
            item["amount"],
            "INR",
            "category",
        )

        add(
            f"category_{index}_share",
            f"{category} share of total debits",
            item["percentage"],
            "PERCENT",
            "category",
        )

    for item in summary["monthly_cash_flow"][-12:]:

        month = item["month"]

        add(
            f"month_{month}_credit",
            f"{month} credits",
            item["credit"],
            "INR",
            "monthly",
        )

        add(
            f"month_{month}_debit",
            f"{month} debits",
            item["debit"],
            "INR",
            "monthly",
        )

        add(
            f"month_{month}_net",
            f"{month} net cash flow",
            item["net_cash_flow"],
            "INR",
            "monthly",
        )

    return facts

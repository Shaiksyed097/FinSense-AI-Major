"""Financial summaries and cash-flow analytics."""

import pandas as pd


def financial_summary(transactions):

    df = transactions.copy()

    required = {
        "transaction_date",
        "transaction_type",
        "category",
        "amount",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="raise",
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="raise",
    )

    if df["amount"].isna().any() or (df["amount"] <= 0).any():
        raise ValueError("Invalid transaction amounts")

    if not df["transaction_type"].isin(
        ["DEBIT", "CREDIT"]
    ).all():
        raise ValueError("Invalid transaction direction")

    if "currency" in df.columns:

        if not df["currency"].eq("INR").all():
            raise ValueError("Only INR is supported")

    if "account_id" in df.columns:

        if df["account_id"].nunique() > 1:
            raise ValueError("Analyze one account at a time")

    credits = df[df["transaction_type"] == "CREDIT"]

    debits = df[df["transaction_type"] == "DEBIT"]

    income = credits[
        credits["category"] == "Salary & Income"
    ]["amount"].sum()

    total_credit = credits["amount"].sum()

    total_debit = debits["amount"].sum()

    net_cash_flow = total_credit - total_debit

    category_spending = (
        debits.groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    categories = []

    for category, amount in category_spending.items():

        categories.append({
            "category": category,
            "amount": round(float(amount), 2),
            "percentage": round(
                float(amount / total_debit * 100), 2
            ) if total_debit else 0,
        })

    df["month"] = (
        df["transaction_date"]
        .dt.to_period("M")
        .astype(str)
    )

    monthly = []

    for month, group in df.groupby("month"):

        credit = group.loc[
            group["transaction_type"] == "CREDIT",
            "amount",
        ].sum()

        debit = group.loc[
            group["transaction_type"] == "DEBIT",
            "amount",
        ].sum()

        monthly.append({
            "month": month,
            "credit": round(float(credit), 2),
            "debit": round(float(debit), 2),
            "net_cash_flow": round(
                float(credit - debit), 2
            ),
        })

    return {
        "transaction_count": len(df),
        "salary_and_income": round(float(income), 2),
        "total_credit": round(float(total_credit), 2),
        "total_debit": round(float(total_debit), 2),
        "net_cash_flow": round(float(net_cash_flow), 2),
        "cash_flow_surplus_rate": (
            round(float(net_cash_flow / total_credit * 100), 2)
            if total_credit else None
        ),
        "category_debits": categories,
        "monthly_cash_flow": monthly,
    }

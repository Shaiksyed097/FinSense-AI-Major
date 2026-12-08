"""Generate reproducible synthetic financial histories."""

from pathlib import Path
import json

import numpy as np
import pandas as pd


SEED = 42
ACCOUNTS = 100
MONTHS = 24

rng = np.random.default_rng(SEED)

OUTPUT = Path("data/synthetic")
OUTPUT.mkdir(parents=True, exist_ok=True)

rows = []

months = pd.period_range(
    "2024-12",
    periods=MONTHS,
    freq="M",
)


def add_transaction(
    account,
    month,
    day,
    merchant,
    category,
    amount,
    direction="DEBIT",
    recurring=False,
    anomaly=False,
    anomaly_type=None,
):

    day = min(day, month.days_in_month)

    date = month.start_time + pd.Timedelta(
        days=day - 1
    )

    rows.append({
        "account_id": account,
        "transaction_date": date.strftime("%Y-%m-%d"),
        "merchant": merchant,
        "category": category,
        "amount": round(float(amount), 2),
        "currency": "INR",
        "transaction_type": direction,
        "is_recurring": recurring,
        "is_anomaly": anomaly,
        "anomaly_type": anomaly_type,
        "is_synthetic": True,
    })


for account_index in range(ACCOUNTS):

    account = f"LEDGER-{account_index + 1:04d}"

    salary = int(rng.integers(25000, 150001))

    rent = round(salary * rng.uniform(0.15, 0.30))

    emi = round(salary * rng.uniform(0.05, 0.15))

    has_emi = rng.random() < 0.60

    has_netflix = rng.random() < 0.65

    spending_scale = salary / 60000

    for month_index, month in enumerate(months):

        # Stable monthly income

        monthly_salary = salary * (
            1.05 if month_index >= 12 else 1
        )

        add_transaction(
            account, month, 1,
            "Employer Payroll",
            "Salary & Income",
            monthly_salary,
            direction="CREDIT",
            recurring=True,
        )

        # Recurring obligations

        add_transaction(
            account, month, 5,
            "House Rent",
            "Rent & Housing",
            rent,
            recurring=True,
        )

        if has_emi:

            add_transaction(
                account, month, 7,
                "Loan EMI",
                "EMI & Loans",
                emi,
                recurring=True,
            )

        if has_netflix:

            add_transaction(
                account, month, 12,
                "Netflix",
                "Subscriptions",
                499,
                recurring=True,
            )

        add_transaction(
            account, month, 15,
            "Electricity Board",
            "Utilities",
            rng.uniform(800, 2500),
            recurring=True,
        )

        add_transaction(
            account, month, 18,
            "Jio",
            "Utilities",
            299,
            recurring=True,
        )

        # Ordinary variable expenses

        profiles = [
            ("Swiggy", "Food & Dining", 8, 150, 800),
            ("Zomato", "Food & Dining", 5, 150, 900),
            ("DMart", "Groceries", 5, 400, 2500),
            ("Uber", "Travel & Transport", 6, 100, 700),
            ("Amazon", "Shopping", 3, 300, 3000),
            ("Indian Oil", "Fuel", 3, 500, 2000),
            ("Apollo Pharmacy", "Healthcare", 2, 100, 1500),
            ("PVR", "Entertainment", 2, 200, 1200),
            ("Local Salon", "Personal Care", 2, 150, 800),
        ]

        seasonal = (
            1.20 if month.month in {10, 11, 12}
            else 1.0
        )

        for merchant, category, frequency, low, high in profiles:

            count = rng.poisson(frequency)

            for _ in range(count):

                amount = (
                    rng.uniform(low, high)
                    * spending_scale
                    * seasonal
                )

                add_transaction(
                    account,
                    month,
                    int(rng.integers(1, month.days_in_month + 1)),
                    merchant,
                    category,
                    amount,
                )

        # Inject unusual spending events

        if rng.random() < 0.15:

            add_transaction(
                account, month,
                int(rng.integers(1, month.days_in_month + 1)),
                "Amazon",
                "Shopping",
                rng.uniform(12000, 30000) * spending_scale,
                anomaly=True,
                anomaly_type="UNUSUAL_AMOUNT",
            )

        if rng.random() < 0.10:

            add_transaction(
                account, month,
                int(rng.integers(1, month.days_in_month + 1)),
                "Unfamiliar Merchant",
                "Shopping",
                rng.uniform(3000, 12000) * spending_scale,
                anomaly=True,
                anomaly_type="UNFAMILIAR_MERCHANT",
            )


df = pd.DataFrame(rows)

df = df.sort_values(
    ["account_id", "transaction_date"],
    kind="stable",
).reset_index(drop=True)

df.insert(
    0,
    "transaction_id",
    [f"FIN-{i + 1:08d}" for i in range(len(df))],
)

assert df["transaction_id"].is_unique
assert (df["amount"] > 0).all()
assert df["account_id"].nunique() == ACCOUNTS

path = OUTPUT / "financial_history.csv"

df.to_csv(path, index=False)

summary = {
    "seed": SEED,
    "records": len(df),
    "accounts": int(df["account_id"].nunique()),
    "months": MONTHS,
    "start_date": df["transaction_date"].min(),
    "end_date": df["transaction_date"].max(),
    "recurring_records": int(df["is_recurring"].sum()),
    "anomaly_records": int(df["is_anomaly"].sum()),
    "anomaly_rate": float(df["is_anomaly"].mean()),
    "synthetic": True,
}

Path("docs/financial_history_audit.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8",
)

print(json.dumps(summary, indent=2))

print("\n========== SAMPLE RECORDS ==========")
print(df.head(10).to_string(index=False))

print("\nFINANCIAL HISTORY GENERATION COMPLETED")

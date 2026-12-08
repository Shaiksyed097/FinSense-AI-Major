"""Evaluate financial intelligence modules."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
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


df = pd.read_csv(
    "data/synthetic/financial_history.csv"
)

df["transaction_date"] = pd.to_datetime(
    df["transaction_date"]
)

print("Total transactions:", len(df))
print("Total accounts:", df["account_id"].nunique())

cutoff = pd.Timestamp("2026-06-01")

anomaly_true = []
anomaly_pred = []

recurring_true = []
recurring_pred = []

forecast_errors = []

model_counts = {}

sample_results = {}

for index, (account_id, account) in enumerate(
    df.groupby("account_id"), 1
):

    historical = account[
        account["transaction_date"] < cutoff
    ]

    future = account[
        account["transaction_date"] >= cutoff
    ]

    # Anomaly detection

    detector = FinancialAnomalyDetector()

    detector.fit(historical)

    anomalies = detector.predict(future)

    truth = future.set_index(
        "transaction_id"
    )["is_anomaly"].to_dict()

    for result in anomalies:

        anomaly_true.append(
            int(truth[result["transaction_id"]])
        )

        anomaly_pred.append(
            int(result["is_flagged"])
        )

    # Retrospective recurring detection

    recurring = detect_recurring_transactions(
        account
    )

    recurring_ids = {
        transaction_id
        for result in recurring
        for transaction_id in result["transaction_ids"]
    }

    recurring_true.extend(
        account["is_recurring"].astype(int).tolist()
    )

    recurring_pred.extend(
        account["transaction_id"]
        .isin(recurring_ids)
        .astype(int)
        .tolist()
    )

    # Expense forecasting

    forecast = forecast_expenses(
        account,
        horizon=3,
    )

    if forecast["status"] == "FORECAST_AVAILABLE":

        forecast_errors.append(
            forecast["holdout_mae"]
        )

        selected = forecast["selected_model"]

        model_counts[selected] = (
            model_counts.get(selected, 0) + 1
        )

    if index == 1:

        sample_results = {
            "account_id": account_id,
            "flagged_anomalies": [
                item for item in anomalies
                if item["is_flagged"]
            ],
            "recurring_payments": recurring,
            "forecast": forecast,
        }

    if index % 10 == 0:

        print(
            f"Processed {index} accounts",
            flush=True,
        )


def binary_metrics(y_true, y_pred):

    return {
        "records": len(y_true),
        "actual_positives": int(sum(y_true)),
        "predicted_positives": int(sum(y_pred)),
        "precision": float(
            precision_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "f1": float(
            f1_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "confusion_matrix": confusion_matrix(
            y_true, y_pred, labels=[0, 1]
        ).tolist(),
    }


report = {
    "accounts": int(df["account_id"].nunique()),
    "transactions": len(df),
    "anomaly_detection": binary_metrics(
        anomaly_true, anomaly_pred
    ),
    "recurring_detection": binary_metrics(
        recurring_true, recurring_pred
    ),
    "forecasting": {
        "evaluated_accounts": len(forecast_errors),
        "mean_account_holdout_mae": (
            float(np.mean(forecast_errors))
            if forecast_errors else None
        ),
        "selected_model_counts": model_counts,
    },
    "limitations": [
        "Synthetic ledger evaluation only.",
        "Anomaly evaluation uses future debit transactions.",
        "Recurring evaluation is retrospective.",
        "Forecast evaluation uses rolling one-month predictions.",
        "Anomaly flags do not establish fraud.",
    ],
}

output = Path("docs/financial_evaluation")

output.mkdir(parents=True, exist_ok=True)

(output / "analytics_metrics.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8",
)

(output / "sample_account_analysis.json").write_text(
    json.dumps(sample_results, indent=2),
    encoding="utf-8",
)

print("\n========== FINAL FINANCIAL INTELLIGENCE METRICS ==========")

print(json.dumps(report, indent=2))

print("\n========== SAMPLE RECURRING PAYMENTS ==========")

for item in sample_results["recurring_payments"]:

    print(
        item["merchant"],
        "| Amount:", item["typical_amount"],
        "| Type:", item["payment_type"],
        "| Next:", item["estimated_next_payment"],
    )

print("\n========== SAMPLE EXPENSE FORECAST ==========")

print(json.dumps(
    sample_results["forecast"],
    indent=2,
))

print("\nFINANCIAL INTELLIGENCE EVALUATION COMPLETED")

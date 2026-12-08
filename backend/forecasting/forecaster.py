"""Monthly debit forecasting with chronological backtesting."""

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression


def moving_average(values):

    return float(np.mean(values[-3:]))


def linear_trend(values):

    x = np.arange(len(values)).reshape(-1, 1)

    model = LinearRegression()

    model.fit(x, values)

    return max(
        0.0,
        float(model.predict([[len(values)]])[0]),
    )


def seasonal_naive(values):

    return float(values[-12])


METHODS = {
    "moving_average_3": moving_average,
    "linear_trend": linear_trend,
    "seasonal_naive": seasonal_naive,
}


def forecast_expenses(transactions, horizon=3):

    if not 1 <= horizon <= 12:
        raise ValueError("Horizon must be between 1 and 12")

    df = transactions.copy()

    if df["account_id"].nunique() > 1:
        raise ValueError("Analyze one account at a time")

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="raise",
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="raise",
    )

    df = df[
        df["transaction_type"] == "DEBIT"
    ].copy()

    if df.empty:
        return {"status": "INSUFFICIENT_HISTORY"}

    df["month"] = (
        df["transaction_date"].dt.to_period("M")
    )

    monthly = (
        df.groupby("month")["amount"]
        .sum()
        .sort_index()
    )

    expected_months = pd.period_range(
        monthly.index.min(),
        monthly.index.max(),
        freq="M",
    )

    if len(monthly) < 18:
        return {
            "status": "INSUFFICIENT_HISTORY",
            "available_months": len(monthly),
            "required_months": 18,
        }

    if not monthly.index.equals(expected_months):
        return {
            "status": "MISSING_MONTHS",
            "message": "Continuous monthly history required",
        }

    values = monthly.to_numpy(dtype=float)

    # Reserve the last three months for final evaluation.

    selection_end = len(values) - 3

    metrics = {}

    for name, method in METHODS.items():

        errors = []

        for index in range(12, selection_end):

            prediction = method(values[:index])

            errors.append(
                abs(values[index] - prediction)
            )

        metrics[name] = {
            "validation_mae": float(np.mean(errors)),
            "validation_months": len(errors),
        }

    selected = min(
        metrics,
        key=lambda name: metrics[name]["validation_mae"],
    )

    method = METHODS[selected]

    test_errors = []

    for index in range(selection_end, len(values)):

        prediction = method(values[:index])

        test_errors.append(
            abs(values[index] - prediction)
        )

    test_mae = float(np.mean(test_errors))

    history = values.tolist()

    forecasts = []

    last_month = monthly.index[-1]

    for step in range(1, horizon + 1):

        predicted = max(
            0.0,
            method(np.asarray(history)),
        )

        history.append(predicted)

        forecasts.append({
            "month": str(last_month + step),
            "predicted_debits": round(predicted, 2),
        })

    return {
        "status": "FORECAST_AVAILABLE",
        "selected_model": selected,
        "historical_months": len(monthly),
        "validation_metrics": metrics,
        "holdout_mae": round(test_mae, 2),
        "holdout_months": 3,
        "forecast": forecasts,
        "limitations": [
            "Forecasts estimate total debits.",
            "Complete monthly statements are assumed.",
            "Future unusual spending cannot be predicted reliably.",
            "No statistically calibrated prediction intervals.",
        ],
    }

"""Account-specific financial anomaly detection."""

import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest


class FinancialAnomalyDetector:

    def __init__(self, contamination=0.02):

        self.model = IsolationForest(
            n_estimators=150,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )

        self.fitted = False

    def _prepare(self, transactions):

        df = transactions.copy()

        df["transaction_date"] = pd.to_datetime(
            df["transaction_date"],
            errors="raise",
        )

        df["amount"] = pd.to_numeric(
            df["amount"],
            errors="raise",
        )

        if not np.isfinite(df["amount"]).all():
            raise ValueError("Non-finite amount")

        if (df["amount"] <= 0).any():
            raise ValueError("Invalid amount")

        if df["account_id"].nunique() != 1:
            raise ValueError("Use one account at a time")

        return df

    def _features(self, df):

        medians = df["category"].map(
            self.category_medians
        ).fillna(self.global_median)

        merchant_frequency = df["merchant"].map(
            self.merchant_frequency
        ).fillna(0)

        return pd.DataFrame({
            "log_amount": np.log1p(df["amount"]),
            "amount_ratio": df["amount"] / medians,
            "merchant_frequency": merchant_frequency,
            "day_of_month": df["transaction_date"].dt.day,
            "day_of_week": df["transaction_date"].dt.day_of_week,
        }, index=df.index)

    def fit(self, transactions):

        df = self._prepare(transactions)

        self.account_id = df["account_id"].iloc[0]

        df = df[
            df["transaction_type"] == "DEBIT"
        ].copy()

        if len(df) < 50:
            raise ValueError(
                "At least 50 historical debits required"
            )

        self.global_median = float(
            df["amount"].median()
        )

        self.category_medians = (
            df.groupby("category")["amount"]
            .median()
            .to_dict()
        )

        self.merchant_frequency = (
            df["merchant"]
            .value_counts(normalize=True)
            .to_dict()
        )

        self.history_end = df["transaction_date"].max()

        self.model.fit(self._features(df))

        self.fitted = True

        return self

    def predict(self, transactions):

        if not self.fitted:
            raise RuntimeError("Fit detector first")

        df = self._prepare(transactions)

        if df["account_id"].iloc[0] != self.account_id:
            raise ValueError("Account mismatch")

        if (df["transaction_date"] <= self.history_end).any():
            raise ValueError(
                "Prediction records must follow training history"
            )

        df = df[
            df["transaction_type"] == "DEBIT"
        ].copy()

        if df.empty:
            return []

        features = self._features(df)

        scores = -self.model.decision_function(features)

        predictions = self.model.predict(features)

        results = []

        for position, (_, row) in enumerate(df.iterrows()):

            reasons = []

            ratio = float(
                features.iloc[position]["amount_ratio"]
            )

            if predictions[position] == -1:
                reasons.append("ISOLATION_FOREST_OUTLIER")

            if ratio >= 5:
                reasons.append("UNUSUAL_AMOUNT")

            raw_merchant = row["merchant"]

            merchant = (
                None
                if pd.isna(raw_merchant)
                else str(raw_merchant).strip() or None
            )

            if merchant is None:
                reasons.append("UNKNOWN_MERCHANT")
            elif merchant not in self.merchant_frequency:
                reasons.append("UNFAMILIAR_MERCHANT")

            results.append({
                "transaction_id": row["transaction_id"],
                "merchant": merchant,
                "category": row["category"],
                "amount": float(row["amount"]),
                "anomaly_score": float(scores[position]),
                "amount_to_category_median": round(ratio, 2),
                "is_flagged": bool(reasons),
                "reasons": reasons,
                "status": (
                    "REVIEW_RECOMMENDED"
                    if reasons else "NORMAL"
                ),
            })

        return results

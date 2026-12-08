"""Automated exploratory data analysis for FinSense AI 2.0."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from backend.config.dataset_config import (
    SYNTHETIC_DATA_DIR,
    DOCS_DIR,
)

from backend.preprocess import clean_transaction_text


OUTPUT_DIR = DOCS_DIR / "eda"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")


def save_chart(name):

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / name,
        dpi=180,
        bbox_inches="tight",
    )

    plt.close()


def main():

    dataset_path = (
        SYNTHETIC_DATA_DIR / "finsense_full.csv"
    )

    if not dataset_path.exists():
        raise FileNotFoundError(dataset_path)

    df = pd.read_csv(dataset_path)

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"]
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="raise",
    )

    df["text_length"] = (
        df["transaction_text"].str.len()
    )

    df["word_count"] = (
        df["transaction_text"].str.split().str.len()
    )

    df["legacy_cleaned_text"] = (
        df["transaction_text"].map(
            clean_transaction_text
        )
    )

    eligible = df[
        df["classification_eligible"] == True
    ].copy()

    print("\n========== DATASET OVERVIEW ==========")

    print("Shape:", df.shape)
    print("Transactions:", len(df))
    print("Categories:", df["category"].nunique())
    print("Subcategories:", df["subcategory"].nunique())
    print("Merchant groups:", df["merchant_group"].nunique())
    print("Accounts:", df["account_id"].nunique())
    print("Payment modes:", df["payment_mode"].nunique())
    print("Eligible records:", len(eligible))
    print("Excluded records:", len(df) - len(eligible))

    print("\n========== MISSING VALUES ==========")

    missing = df.isna().sum()

    print(missing[missing > 0])

    print("\n========== DUPLICATE AUDIT ==========")

    print(
        "Duplicate transaction IDs:",
        df["transaction_id"].duplicated().sum(),
    )

    print(
        "Duplicate raw narrations:",
        df["transaction_text"].duplicated().sum(),
    )

    print(
        "Unique normalized narrations:",
        df["cleaned_text"].nunique(),
    )

    print(
        "Unique legacy-cleaned narrations:",
        df["legacy_cleaned_text"].nunique(),
    )

    print("\n========== AMOUNT STATISTICS ==========")

    print(df["amount"].describe())

    print("\n========== TEXT STATISTICS ==========")

    print(df[[
        "text_length",
        "word_count",
    ]].describe())

    # 1. Category distribution
    plt.figure(figsize=(12, 8))

    df["category"].value_counts().sort_values().plot.barh(
        color="teal"
    )

    plt.title("Financial Transaction Category Distribution")
    plt.xlabel("Transactions")

    save_chart("01_category_distribution.png")

    # 2. Dataset partitions
    plt.figure(figsize=(8, 5))

    df["split"].value_counts().plot.bar(
        color=["teal", "steelblue", "slateblue"]
    )

    plt.title("Dataset Partition Distribution")
    plt.ylabel("Transactions")
    plt.xticks(rotation=0)

    save_chart("02_split_distribution.png")

    # 3. Debit and credit
    plt.figure(figsize=(7, 7))

    df["transaction_type"].value_counts().plot.pie(
        autopct="%1.1f%%",
        colors=["steelblue", "seagreen"],
    )

    plt.title("Debit and Credit Distribution")
    plt.ylabel("")

    save_chart("03_transaction_directions.png")

    # 4. Payment modes
    plt.figure(figsize=(11, 6))

    df["payment_mode"].value_counts().plot.bar(
        color="steelblue"
    )

    plt.title("Payment Mode Distribution")
    plt.ylabel("Transactions")
    plt.xticks(rotation=45)

    save_chart("04_payment_modes.png")

    # 5. Narration modes
    plt.figure(figsize=(9, 5))

    df["narration_mode"].value_counts().plot.bar(
        color="teal"
    )

    plt.title("Narration Content Distribution")
    plt.ylabel("Transactions")
    plt.xticks(rotation=20)

    save_chart("05_narration_modes.png")

    # 6. Amount distribution
    plt.figure(figsize=(10, 6))

    sns.histplot(
        data=df,
        x="amount",
        bins=60,
        log_scale=True,
    )

    plt.title("Transaction Amount Distribution")
    plt.xlabel("Amount (INR, logarithmic scale)")

    save_chart("06_amount_distribution.png")

    # 7. Text length distribution
    plt.figure(figsize=(10, 6))

    sns.histplot(
        data=df,
        x="text_length",
        bins=50,
    )

    plt.title("Transaction Narration Length")
    plt.xlabel("Characters")

    save_chart("07_text_length_distribution.png")

    # 8. Monthly transaction counts
    monthly = (
        df.set_index("transaction_date")
        .resample("MS")
        .size()
    )

    plt.figure(figsize=(12, 5))

    monthly.plot(color="teal")

    plt.title("Monthly Synthetic Transaction Counts")
    plt.ylabel("Transactions")
    plt.xlabel("Month")

    save_chart("08_monthly_transactions.png")

    # 9. Category coverage by split
    split_table = pd.crosstab(
        eligible["category"],
        eligible["split"],
    )

    plt.figure(figsize=(9, 11))

    sns.heatmap(
        split_table,
        annot=True,
        fmt="d",
        cmap="Blues",
    )

    plt.title("Eligible Category Coverage by Partition")

    save_chart("09_category_split_heatmap.png")

    # 10. Classification eligibility
    plt.figure(figsize=(7, 7))

    df["classification_eligible"].map({
        True: "Eligible",
        False: "Excluded",
    }).value_counts().plot.pie(
        autopct="%1.1f%%",
        colors=["seagreen", "orange"],
    )

    plt.title("Supervised Classification Eligibility")
    plt.ylabel("")

    save_chart("10_classification_eligibility.png")

    # Export eligible classification partitions.
    # Audit metadata remains available in the full dataset.

    print("\n========== CLASSIFICATION EXPORTS ==========")

    for split in ("train", "validation", "test"):

        partition = eligible[
            eligible["split"] == split
        ]

        path = (
            SYNTHETIC_DATA_DIR
            / f"classification_{split}.csv"
        )

        partition.to_csv(path, index=False)

        print(split, ":", len(partition), "records")

    excluded = df[
        df["classification_eligible"] == False
    ]

    excluded.to_csv(
        SYNTHETIC_DATA_DIR / "uncertainty_cases.csv",
        index=False,
    )

    # Audit exact overlap among eligible records.

    print("\n========== CLASSIFICATION LEAKAGE AUDIT ==========")

    overlaps = {}

    for field in (
        "cleaned_text",
        "legacy_cleaned_text",
        "merchant_group",
        "template_family_id",
        "context_family_id",
    ):

        groups = {
            split: set(
                eligible.loc[
                    eligible["split"] == split,
                    field,
                ].dropna()
            )
            for split in (
                "train",
                "validation",
                "test",
            )
        }

        overlaps[field] = {
            "train_validation": len(
                groups["train"] & groups["validation"]
            ),
            "train_test": len(
                groups["train"] & groups["test"]
            ),
            "validation_test": len(
                groups["validation"] & groups["test"]
            ),
        }

        print(field, ":", overlaps[field])

    report = {
        "total_records": len(df),
        "original_columns": 29,
        "categories": int(df["category"].nunique()),
        "subcategories": int(df["subcategory"].nunique()),
        "merchant_groups": int(
            df["merchant_group"].nunique()
        ),
        "accounts": int(df["account_id"].nunique()),
        "payment_modes": int(df["payment_mode"].nunique()),
        "eligible_records": len(eligible),
        "excluded_records": len(excluded),
        "unique_cleaned_narrations": int(
            df["cleaned_text"].nunique()
        ),
        "mean_text_length": float(
            df["text_length"].mean()
        ),
        "mean_word_count": float(
            df["word_count"].mean()
        ),
        "missing_values": missing.to_dict(),
        "eligible_split_counts": (
            eligible["split"].value_counts().to_dict()
        ),
        "overlap_audit": overlaps,
        "limitations": [
            "All transactions are synthetic.",
            "Exact overlap prevention does not ensure independent generalization.",
            "Merchant and context families may occur across partitions.",
            "Account histories do not model complete financial behavior.",
            "Monthly patterns are generated rather than observed.",
            "Uncertainty cases require separate evaluation.",
        ],
    }

    report_path = OUTPUT_DIR / "eda_summary.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n========== FINAL EDA RESULTS ==========")

    print(
        "Charts generated:",
        len(list(OUTPUT_DIR.glob("*.png"))),
    )

    print("EDA report:", report_path)

    print("Classification records:", len(eligible))
    print("Uncertainty records:", len(excluded))

    print("\nDATASET EDA COMPLETED")


if __name__ == "__main__":
    main()

"""Prepare model-ready and unseen-merchant evaluation data."""

import json
import random
from itertools import combinations

import pandas as pd

from backend.config.categories import CATEGORY_NAMES

from backend.config.dataset_config import (
    SYNTHETIC_DATA_DIR,
    PROCESSED_DATA_DIR,
    DOCS_DIR,
)

from backend.nlp.normalizer import normalize_transaction


SEED = 42
HOLDOUT_FRACTION = 0.15


def main():

    source = SYNTHETIC_DATA_DIR / "finsense_full.csv"

    df = pd.read_csv(source)

    print("\n========== SOURCE DATASET ==========")
    print("Total records:", len(df))

    eligible = df[
        df["classification_eligible"] == True
    ].copy()

    eligible["model_text"] = eligible[
        "transaction_text"
    ].map(normalize_transaction)

    eligible = eligible[
        eligible["model_text"].str.len() > 0
    ].copy()

    # Remove conflicting labels under the production cleaner.

    label_counts = eligible.groupby(
        "model_text"
    )["category"].nunique()

    conflicts = set(
        label_counts[label_counts > 1].index
    )

    before = len(eligible)

    eligible = eligible[
        ~eligible["model_text"].isin(conflicts)
    ].copy()

    conflict_records = before - len(eligible)

    print("Conflicting descriptions:", len(conflicts))
    print("Conflicting records excluded:", conflict_records)

    # Reserve fictional merchant groups for a separate
    # merchant-disjoint synthetic evaluation benchmark.

    rng = random.Random(SEED)

    group_categories = eligible.groupby(
        "merchant_group"
    )["category"].nunique()

    single_category_groups = set(
        group_categories[group_categories == 1].index
    )

    holdout_groups = set()

    for category in CATEGORY_NAMES:

        candidates = sorted(set(
            eligible.loc[
                (eligible["category"] == category)
                & (eligible["merchant_is_fictional"] == True),
                "merchant_group",
            ]
        ) & single_category_groups)

        if len(candidates) < 2:
            raise ValueError(
                f"Insufficient holdout groups: {category}"
            )

        count = max(
            1, round(len(candidates) * HOLDOUT_FRACTION)
        )

        holdout_groups.update(
            rng.sample(candidates, count)
        )

    holdout = eligible[
        eligible["merchant_group"].isin(holdout_groups)
    ].copy()

    regular = eligible[
        ~eligible["merchant_group"].isin(holdout_groups)
    ].copy()

    train = regular[
        regular["split"] == "train"
    ].copy()

    validation = regular[
        regular["split"] == "validation"
    ].copy()

    test = regular[
        regular["split"] == "test"
    ].copy()

    # Enforce exact production-text separation.
    # Preserve training rows and filter subsequent partitions.

    seen = set(train["model_text"])

    validation = validation[
        ~validation["model_text"].isin(seen)
    ].copy()

    seen.update(validation["model_text"])

    test = test[
        ~test["model_text"].isin(seen)
    ].copy()

    seen.update(test["model_text"])

    # Evaluate unseen merchants only when a merchant
    # was intended to appear in the original narration.

    holdout = holdout[
        (holdout["merchant_visible"] == True)
        & ~holdout["model_text"].isin(seen)
    ].copy()

    partitions = {
        "train": train,
        "validation": validation,
        "test": test,
        "unseen_merchant_test": holdout,
    }

    print("\n========== MODEL-READY DATA ==========")

    for name, frame in partitions.items():

        missing = set(CATEGORY_NAMES) - set(
            frame["category"]
        )

        if missing:
            raise ValueError(
                f"{name} missing categories: {missing}"
            )

        print(
            f"{name:25s}: {len(frame):,} records"
        )

    print("\n========== PRODUCTION LEAKAGE AUDIT ==========")

    overlap_report = {}

    for left, right in combinations(partitions, 2):

        a = partitions[left]
        b = partitions[right]

        text_overlap = len(
            set(a["model_text"])
            & set(b["model_text"])
        )

        merchant_overlap = len(
            set(a["merchant_group"])
            & set(b["merchant_group"])
        )

        key = f"{left}_vs_{right}"

        overlap_report[key] = {
            "production_text_overlap": text_overlap,
            "merchant_group_overlap": merchant_overlap,
        }

        print(key, overlap_report[key])

        assert text_overlap == 0

        if "unseen_merchant_test" in (left, right):
            assert merchant_overlap == 0

    PROCESSED_DATA_DIR.mkdir(
        parents=True, exist_ok=True
    )

    # Strict feature whitelist.
    # Do not train on merchant IDs, category metadata,
    # template IDs or context-family IDs.

    model_columns = [
        "transaction_id",
        "model_text",
        "category",
        "category_id",
    ]

    for name, frame in partitions.items():

        frame[model_columns].to_csv(
            PROCESSED_DATA_DIR / f"model_{name}.csv",
            index=False,
        )

    report = {
        "source_records": len(df),
        "eligible_after_normalization": len(eligible),
        "conflicting_records_excluded": conflict_records,
        "reserved_merchant_groups": len(holdout_groups),
        "partition_counts": {
            name: len(frame)
            for name, frame in partitions.items()
        },
        "category_coverage": {
            name: int(frame["category"].nunique())
            for name, frame in partitions.items()
        },
        "overlap_report": overlap_report,
        "model_input": "model_text",
        "target": "category_id",
        "limitations": [
            "All evaluation data remains synthetic.",
            "Unseen merchant groups do not imply unseen contexts.",
            "Merchant visibility is based on generator metadata.",
            "Template and context family independence is not guaranteed.",
        ],
    }

    report_path = DOCS_DIR / "nlp_dataset_audit.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nReserved merchant groups:", len(holdout_groups))
    print("Audit report:", report_path)

    print("\nMODEL DATA PREPARATION PASSED")


if __name__ == "__main__":
    main()

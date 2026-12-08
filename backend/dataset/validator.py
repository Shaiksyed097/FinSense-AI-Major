"""Dataset quality and leakage validation."""

from collections import Counter
from itertools import combinations

from backend.config.categories import CATEGORY_NAMES

from backend.config.transaction_schema import TransactionRecord

from backend.config.dataset_config import (
    DATASET_CONFIG,
    get_category_counts,
    get_split_counts,
)

from backend.preprocess import clean_transaction_text


def validate_dataset(rows, config=DATASET_CONFIG):

    if not rows:
        raise ValueError("Dataset is empty")

    total = len(rows)

    errors = []
    warnings = []

    category_counts = Counter(
        row["category"] for row in rows
    )

    split_counts = Counter(
        row["split"] for row in rows
    )

    unique_ids = {
        row["transaction_id"] for row in rows
    }

    if len(unique_ids) != total:
        errors.append("Duplicate transaction IDs")

    if dict(category_counts) != get_category_counts(
        config=config,
        total_records=total,
    ):
        errors.append("Category allocation mismatch")

    if set(category_counts) != set(CATEGORY_NAMES):
        errors.append("Incomplete category coverage")

    if set(split_counts) != {
        "train", "validation", "test"
    }:
        errors.append("Incomplete split coverage")

    expected_splits = get_split_counts(
        config=config,
        total_records=total,
    )

    for split, target in expected_splits.items():

        if abs(split_counts[split] - target) > max(
            5, total * 0.01
        ):
            warnings.append(
                f"Split allocation deviation: {split}"
            )

    schema_errors = 0

    for row in rows:

        payload = {
            key: row[key]
            for key in TransactionRecord.model_fields
        }

        try:
            TransactionRecord.model_validate(payload)

        except Exception:
            schema_errors += 1

    if schema_errors:
        errors.append(
            f"{schema_errors} invalid transaction records"
        )

    splits = ("train", "validation", "test")

    overlap_report = {}

    for left, right in combinations(splits, 2):

        left_rows = [
            row for row in rows
            if row["split"] == left
        ]

        right_rows = [
            row for row in rows
            if row["split"] == right
        ]

        left_texts = {
            row["cleaned_text"] for row in left_rows
        }

        right_texts = {
            row["cleaned_text"] for row in right_rows
        }

        overlap = left_texts & right_texts

        key = f"{left}_vs_{right}"

        overlap_report[key] = {
            "exact_normalized_overlap": len(overlap),
        }

        if overlap:
            errors.append(
                f"Normalized text leakage: {key}"
            )

        # Audit the original minor-project cleaner too.
        legacy_left = {
            clean_transaction_text(row["transaction_text"])
            for row in left_rows
        }

        legacy_right = {
            clean_transaction_text(row["transaction_text"])
            for row in right_rows
        }

        overlap_report[key]["legacy_cleaner_overlap"] = len(
            legacy_left & legacy_right
        )

        for field in (
            "merchant_group",
            "template_family_id",
            "context_family_id",
        ):

            left_values = {
                row[field] for row in left_rows
                if row[field] is not None
            }

            right_values = {
                row[field] for row in right_rows
                if row[field] is not None
            }

            overlap_report[key][f"{field}_overlap"] = len(
                left_values & right_values
            )

    unique_texts = {
        row["cleaned_text"]
        for row in rows
        if row["cleaned_text"]
    }

    if total >= config.total_records:

        if len(unique_texts) < config.minimum_unique_cleaned_texts:
            errors.append("Unique cleaned text target not met")

    eligible = [
        row for row in rows
        if row["classification_eligible"]
    ]

    eligible_coverage = {}

    for split in splits:

        counts = Counter(
            row["category"]
            for row in eligible
            if row["split"] == split
        )

        eligible_coverage[split] = dict(counts)

        missing = set(CATEGORY_NAMES) - set(counts)

        if missing:
            warnings.append(
                f"{split} missing eligible categories: "
                f"{sorted(missing)}"
            )

    return {
        "total_records": total,
        "unique_transaction_ids": len(unique_ids),
        "unique_raw_narrations": len({
            row["transaction_text"] for row in rows
        }),
        "unique_cleaned_narrations": len(unique_texts),
        "merchant_groups": len({
            row["merchant_group"] for row in rows
        }),
        "categories": len(category_counts),
        "subcategories": len({
            (row["category"], row["subcategory"])
            for row in rows
        }),
        "schema_errors": schema_errors,
        "classification_eligible": len(eligible),
        "classification_excluded": total - len(eligible),
        "insufficient_information": sum(
            row["insufficient_information"]
            for row in rows
        ),
        "normalized_label_conflicts": sum(
            row["normalized_label_conflict"]
            for row in rows
        ),
        "category_distribution": dict(category_counts),
        "split_distribution": dict(split_counts),
        "direction_distribution": dict(Counter(
            row["transaction_type"] for row in rows
        )),
        "narration_distribution": dict(Counter(
            row["narration_mode"] for row in rows
        )),
        "payment_mode_distribution": dict(Counter(
            row["payment_mode"] for row in rows
        )),
        "eligible_category_coverage": eligible_coverage,
        "overlap_report": overlap_report,
        "errors": errors,
        "warnings": warnings,
        "passed": not errors,
    }

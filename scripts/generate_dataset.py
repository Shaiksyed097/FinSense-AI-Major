"""Generate and audit FinSense AI synthetic datasets."""

import argparse
import json
from pathlib import Path

import pandas as pd

from backend.config.dataset_config import (
    DATASET_CONFIG,
    SYNTHETIC_DATA_DIR,
    DOCS_DIR,
    create_dataset_directories,
)

from backend.dataset.generator import generate_dataset
from backend.dataset.validator import validate_dataset


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--pilot",
        action="store_true",
    )

    args = parser.parse_args()

    config = DATASET_CONFIG

    total = (
        config.pilot_records
        if args.pilot
        else config.total_records
    )

    prefix = "pilot" if args.pilot else "full"

    create_dataset_directories()

    print(f"\nGenerating {total:,} synthetic transactions")

    rows = generate_dataset(total)

    report = validate_dataset(rows)

    print("\n========== DATASET QUALITY REPORT ==========")

    for key, value in report.items():

        if not isinstance(value, (dict, list)):
            print(f"{key:35s}: {value}")

    for section in (
        "category_distribution",
        "split_distribution",
        "direction_distribution",
        "narration_distribution",
        "payment_mode_distribution",
        "overlap_report",
    ):

        print(f"\n========== {section.upper()} ==========")

        for key, value in report[section].items():
            print(f"{key}: {value}")

    report_path = DOCS_DIR / f"{prefix}_dataset_audit.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\nErrors:", report["errors"])
    print("Warnings:", report["warnings"])
    print("Audit report:", report_path)

    if not report["passed"]:
        raise SystemExit(
            "Dataset validation failed. CSV export stopped."
        )

    frame = pd.DataFrame(rows)

    output = SYNTHETIC_DATA_DIR / f"finsense_{prefix}.csv"

    frame.to_csv(output, index=False)

    print("\n========== SAMPLE NARRATIONS ==========")

    print(frame[[
        "transaction_text",
        "category",
        "split",
    ]].head(10).to_string(index=False))

    print("\nDataset saved:", output)
    print("Shape:", frame.shape)
    print("DATASET GENERATION AND VALIDATION PASSED")


if __name__ == "__main__":
    main()

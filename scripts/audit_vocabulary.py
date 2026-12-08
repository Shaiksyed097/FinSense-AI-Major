
"""Audit the integrated FinSense AI vocabulary."""

import json
from pathlib import Path
from collections import defaultdict

from backend.config.categories import CATEGORIES

from backend.config.vocabulary_engine import (
    MERCHANTS,
    INDEXES,
    get_merchants,
    lookup_alias,
    lookup_group,
    lookup_merchant_id,
    get_compatible_contexts,
    get_vocabulary_statistics,
    validate_engine,
)


def main():

    stats = validate_engine()

    print("\n========== VOCABULARY ENGINE SUMMARY ==========")

    for key, value in stats.items():
        print(f"{key:30s}: {value}")

    print("\n========== CATEGORY QUALITY AUDIT ==========")

    category_report = []

    for category in CATEGORIES:

        profiles = get_merchants(
            category=category.name
        )

        groups = {
            merchant.merchant_group
            for merchant in profiles
        }

        debit = get_merchants(
            category=category.name,
            direction="DEBIT",
        )

        credit = get_merchants(
            category=category.name,
            direction="CREDIT",
        )

        covered = {
            merchant.subcategory
            for merchant in profiles
        }

        row = {
            "category": category.name,
            "profiles": len(profiles),
            "merchant_groups": len(groups),
            "debit_profiles": len(debit),
            "credit_profiles": len(credit),
            "covered_subcategories": len(covered),
            "required_subcategories": len(
                category.subcategories
            ),
        }

        category_report.append(row)

        print(
            f"{category.name:25s} | "
            f"Profiles: {len(profiles):3d} | "
            f"Groups: {len(groups):3d} | "
            f"DR: {len(debit):3d} | "
            f"CR: {len(credit):3d}"
        )

    print("\n========== CONTEXT COMPATIBILITY AUDIT ==========")

    context_counts = [
        len(get_compatible_contexts(merchant))
        for merchant in MERCHANTS
    ]

    context_stats = {
        "profiles_checked": len(context_counts),
        "minimum_compatible_contexts": min(context_counts),
        "maximum_compatible_contexts": max(context_counts),
        "average_compatible_contexts": round(
            sum(context_counts) / len(context_counts),
            2,
        ),
        "profiles_without_contexts": sum(
            count == 0
            for count in context_counts
        ),
    }

    for key, value in context_stats.items():
        print(f"{key:30s}: {value}")

    print("\n========== MULTI-CATEGORY MERCHANTS ==========")

    multi_category = {}

    for group, profiles in INDEXES["group"].items():

        categories = sorted({
            merchant.category
            for merchant in profiles
        })

        if len(categories) > 1:

            multi_category[group] = categories

            print(group, "->", categories)

    print("\n========== CREDIT CONTEXT EXAMPLES ==========")

    credit_profiles = get_merchants(
        category="Salary & Income",
        subcategory="Salary",
        direction="CREDIT",
    )

    assert credit_profiles

    salary = credit_profiles[0]

    print("Merchant:", salary.canonical_name)

    for context in get_compatible_contexts(salary)[:10]:
        print(context.text)

    print("\n========== DIRECTION COVERAGE AUDIT ==========")

    direction_coverage = defaultdict(set)

    for merchant in MERCHANTS:

        key = (
            merchant.category,
            merchant.subcategory,
        )

        direction_coverage[key].add(
            merchant.transaction_type.value
        )

    warnings = []

    for subcategory in (
        "Peer-to-Peer",
        "Self Transfer",
        "Family Transfer",
        "Bank Transfer",
    ):

        key = ("Transfers", subcategory)

        missing = (
            {"DEBIT", "CREDIT"}
            - direction_coverage[key]
        )

        if missing:

            warning = (
                f"Transfers / {subcategory}: "
                f"missing directions {sorted(missing)}"
            )

            warnings.append(warning)

    if warnings:

        for warning in warnings:
            print("WARNING:", warning)

    else:
        print("Transfer direction coverage: COMPLETE")

    print("\n========== INTEGRATION TESTS ==========")

    assert not warnings, (
    f"Unresolved direction coverage warnings: {warnings}"
    )
    print("Complete transfer direction coverage: PASSED")

    assert len(MERCHANTS) == 605
    print("Merchant integration: PASSED")

    assert stats["merchant_groups"] == 575
    print("Merchant group integration: PASSED")

    assert stats["unique_aliases"] == 2569
    print("Alias integration: PASSED")

    assert stats["unique_context_phrases"] >= 3036
    print("Context integration: PASSED")

    assert stats["subcategories"] == 98
    print("Taxonomy integration: PASSED")

    assert len({
        m.category
        for m in lookup_alias(" AMAZON ")
    }) == 4
    print("Ambiguous merchant lookup: PASSED")

    assert lookup_group("amazon")
    print("Merchant group lookup: PASSED")

    first = MERCHANTS[0]

    assert lookup_merchant_id(
        first.merchant_id
    ) == first
    print("Merchant ID lookup: PASSED")

    assert not lookup_alias("unknown_xyz_123")
    print("Unknown merchant lookup: PASSED")

    assert all(
        m.transaction_type.value == "CREDIT"
        for m in get_merchants(direction="CREDIT")
    )
    print("Direction filtering: PASSED")

    assert all(
        m.is_fictional
        for m in get_merchants(fictional=True)
    )
    print("Fictional merchant filtering: PASSED")

    assert all(context_counts)
    print("Context compatibility: PASSED")

    for merchant in get_merchants(direction="CREDIT"):

        assert all(
            not context.text.startswith(
                ("payment for ", "towards ")
            )
            for context in get_compatible_contexts(
                merchant
            )
        )

    print("Credit context wrapper filtering: PASSED")

    print("\n========== SAVING AUDIT REPORT ==========")

    report = {
        "statistics": get_vocabulary_statistics(),
        "category_distribution": category_report,
        "context_compatibility": context_stats,
        "multi_category_merchants": multi_category,
        "warnings": warnings,
        "limitations": [
            "Merchant amount ranges are synthetic assumptions.",
            "Fictional merchants are generated programmatically.",
            "Context variants are not independent examples.",
            "Context filtering uses heuristic rules.",
            "Synthetic vocabulary does not establish real-world accuracy.",
        ],
        "integration_tests_passed": 14,
    }

    project_root = Path(__file__).resolve().parents[1]

    report_path = (
        project_root
        / "docs"
        / "vocabulary_audit.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("Report saved:", report_path)

    print("\n========== FINAL RESULTS ==========")

    print("Integration tests: 14/14")
    print("Audit warnings:", len(warnings))

    print("\nALL VOCABULARY INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    main()

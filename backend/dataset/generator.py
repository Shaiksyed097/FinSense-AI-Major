"""Integrated synthetic financial transaction generator."""

import random
from collections import defaultdict

from backend.config.dataset_config import (
    DATASET_CONFIG,
    get_category_counts,
    get_split_counts,
)

from backend.config.transaction_schema import (
    TransactionRecord,
    DataSource,
)

from backend.config.vocabulary_engine import lookup_alias

from backend.dataset.templates import (
    get_templates,
    render_narration,
)

from backend.dataset.augmentation import augment_text

from backend.dataset.metadata import (
    generate_transaction_id,
    generate_account_id,
    generate_transaction_date,
    generate_reference,
    generate_amount,
)

from backend.dataset.sampling import (
    sample_merchant,
    sample_content,
)

from backend.dataset.splitter import (
    normalize_for_audit,
    assign_splits,
)


def generate_dataset(total_records=None, config=DATASET_CONFIG):

    total = (
        config.total_records
        if total_records is None
        else total_records
    )

    if total < 1:
        raise ValueError("Dataset size must be positive")

    rng = random.Random(config.random_seed)

    category_counts = get_category_counts(
        config=config,
        total_records=total,
    )

    categories = [
        category
        for category, count in category_counts.items()
        for _ in range(count)
    ]

    rng.shuffle(categories)

    rows = []

    for index, category in enumerate(categories, start=1):

        merchant = sample_merchant(category, rng)

        content = sample_content(
            merchant,
            rng,
            config=config,
        )

        payment_mode = rng.choice(merchant.payment_modes)

        template = rng.choice(get_templates(payment_mode))

        amount = generate_amount(merchant, rng)

        reference = generate_reference(rng)

        narration = render_narration(
            template=template,
            content=content.text,
            direction=merchant.transaction_type,
            reference=reference,
            amount=amount,
        )

        augmented = augment_text(
            narration,
            rng,
            config=config,
        )

        record = TransactionRecord(
            transaction_id=generate_transaction_id(index),
            account_id=generate_account_id(rng, config),
            transaction_date=generate_transaction_date(
                rng, config
            ),
            transaction_text=augmented,
            merchant=merchant.canonical_name,
            merchant_group=merchant.merchant_group,
            amount=amount,
            currency=config.currency,
            transaction_type=merchant.transaction_type,
            payment_mode=payment_mode,
            category=merchant.category,
            subcategory=merchant.subcategory,
            template_id=template.template_id,
            source=DataSource.SYNTHETIC,
            is_synthetic=True,
        )

        row = record.to_dataset_row()

        cleaned = normalize_for_audit(augmented)

        insufficient = (
            content.insufficient_information
            or not cleaned
        )

        if content.narration_mode == "merchant_only":

            matching_profiles = lookup_alias(content.text)

            matching_categories = {
                profile.category
                for profile in matching_profiles
                if profile.transaction_type
                == merchant.transaction_type
            }

            if len(matching_categories) > 1:
                insufficient = True

        row.update({
            "cleaned_text": cleaned,
            "original_narration": narration,
            "merchant_id": merchant.merchant_id,
            "template_family_id": template.family_id,
            "context_family_id": content.context_family_id,
            "narration_mode": content.narration_mode,
            "merchant_visible": content.merchant_visible,
            "merchant_is_fictional": merchant.is_fictional,
            "insufficient_information": insufficient,
            "classification_eligible": not insufficient,
            "dataset_version": config.dataset_version,
        })

        rows.append(row)

        if index % 10000 == 0:
            print(f"Generated {index:,}/{total:,} records")

    # Exclude conflicting normalized descriptions from
    # ordinary supervised classification.
    labels_by_text = defaultdict(set)

    for row in rows:
        labels_by_text[row["cleaned_text"]].add(
            row["category"]
        )

    for row in rows:

        conflict = len(
            labels_by_text[row["cleaned_text"]]
        ) > 1

        row["normalized_label_conflict"] = conflict

        if conflict:
            row["classification_eligible"] = False

    rows = assign_splits(
        rows,
        targets=get_split_counts(
            config=config,
            total_records=total,
        ),
        seed=config.random_seed,
    )

    return rows

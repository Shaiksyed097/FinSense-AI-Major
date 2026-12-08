
"""Integrated vocabulary engine for FinSense AI 2.0."""

from collections import defaultdict

from backend.config.categories import CATEGORIES

from backend.config.merchant_schema import normalize_alias

from backend.config.merchant_expansion import (
    EXPANDED_MERCHANTS,
    validate_expansion,
)

from backend.config.context_vocabulary import (
    get_contexts,
    get_all_contexts,
    validate_context_vocabulary,
)


VOCABULARY_ENGINE_VERSION = "2.0.0"

MERCHANTS = EXPANDED_MERCHANTS

CONTEXTS = get_all_contexts()


# --------------------------------------------------
# MERCHANT INDEXES
# --------------------------------------------------

def build_indexes():

    category_index = defaultdict(list)
    subcategory_index = defaultdict(list)
    group_index = defaultdict(list)
    alias_index = defaultdict(list)
    direction_index = defaultdict(list)
    id_index = {}

    for merchant in MERCHANTS:

        category_index[merchant.category].append(
            merchant
        )

        key = (
            merchant.category,
            merchant.subcategory,
        )

        subcategory_index[key].append(merchant)

        group_index[merchant.merchant_group].append(
            merchant
        )

        direction_index[
            merchant.transaction_type.value
        ].append(merchant)

        id_index[merchant.merchant_id] = merchant

        for alias in merchant.normalized_aliases:
            alias_index[alias].append(merchant)

    def freeze_index(index):
        return {
            key: tuple(values)
            for key, values in index.items()
        }

    return {
        "category": freeze_index(category_index),
        "subcategory": freeze_index(subcategory_index),
        "group": freeze_index(group_index),
        "alias": freeze_index(alias_index),
        "direction": freeze_index(direction_index),
        "id": id_index,
    }


INDEXES = build_indexes()


# --------------------------------------------------
# PUBLIC LOOKUP FUNCTIONS
# --------------------------------------------------

def get_merchants(
    category=None,
    subcategory=None,
    direction=None,
    fictional=None,
):

    if subcategory is not None and category is None:
        raise ValueError(
            "Category is required with subcategory."
        )

    if category and subcategory:

        candidates = INDEXES["subcategory"].get(
            (category, subcategory),
            (),
        )

    elif category:

        candidates = INDEXES["category"].get(
            category,
            (),
        )

    else:
        candidates = MERCHANTS

    if direction is not None:

        direction = direction.strip().upper()

        if direction not in {"DEBIT", "CREDIT"}:
            raise ValueError(
                "Direction must be DEBIT or CREDIT."
            )

        candidates = tuple(
            merchant
            for merchant in candidates
            if merchant.transaction_type.value
            == direction
        )

    if fictional is not None:

        candidates = tuple(
            merchant
            for merchant in candidates
            if merchant.is_fictional == fictional
        )

    return tuple(candidates)


def lookup_alias(alias):

    return INDEXES["alias"].get(
        normalize_alias(alias),
        (),
    )


def lookup_group(group):

    return INDEXES["group"].get(group, ())


def lookup_merchant_id(merchant_id):

    return INDEXES["id"].get(merchant_id)


# --------------------------------------------------
# DIRECTION-AWARE CONTEXT SELECTION
# --------------------------------------------------

CREDIT_MARKERS = {
    "received", "credit", "credited",
    "incoming", "inward",
}

DEBIT_MARKERS = {
    "sent", "debit", "debited",
    "outgoing", "outward",
}


def get_compatible_contexts(merchant):
    """Return contexts compatible with a merchant profile."""

    candidates = get_contexts(
        merchant.category,
        merchant.subcategory,
    )

    direction = merchant.transaction_type.value

    compatible = []

    # Preserve the merchant's original context families.
    merchant_keywords = {
        normalize_alias(keyword)
        for keyword in merchant.keywords
    }

    for context in candidates:

        text = context.text

        # Recover the underlying phrase from its wrapper.
        base_phrase = text

        if base_phrase.startswith("payment for "):
            base_phrase = base_phrase[len("payment for "):]

        elif base_phrase.startswith("towards "):
            base_phrase = base_phrase[len("towards "):]

        elif base_phrase.endswith(" transaction"):
            base_phrase = base_phrase[:-len(" transaction")]

        # Seed phrases from another profile may describe
        # an incompatible transaction direction.
        if (
            context.origin == "SEED"
            and base_phrase not in merchant_keywords
        ):
            continue

        if direction == "CREDIT":

            # Incoming transactions should not use
            # outgoing-payment wrappers.
            if text.startswith(
                ("payment for ", "towards ")
            ):
                continue

        # Transfers may have both incoming and outgoing
        # profiles under the same subcategory.
        if merchant.category == "Transfers":

            words = set(base_phrase.split())

            if (
                direction == "DEBIT"
                and words & CREDIT_MARKERS
            ):
                continue

            if (
                direction == "CREDIT"
                and words & DEBIT_MARKERS
            ):
                continue

        compatible.append(context)

    return tuple(compatible)


# --------------------------------------------------
# VOCABULARY STATISTICS
# --------------------------------------------------

def get_vocabulary_statistics():

    return {
        "version": VOCABULARY_ENGINE_VERSION,

        "merchant_profiles": len(MERCHANTS),

        "merchant_groups": len(INDEXES["group"]),

        "unique_aliases": len(INDEXES["alias"]),

        "categories": len(INDEXES["category"]),

        "subcategories": len(INDEXES["subcategory"]),

        "context_entries": len(CONTEXTS),

        "unique_context_phrases": len({
            context.text
            for context in CONTEXTS
        }),

        "context_families": len({
            context.family_id
            for context in CONTEXTS
        }),

        "fictional_profiles": sum(
            merchant.is_fictional
            for merchant in MERCHANTS
        ),

        "non_fictional_profiles": sum(
            not merchant.is_fictional
            for merchant in MERCHANTS
        ),

        "debit_profiles": len(
            INDEXES["direction"].get("DEBIT", ())
        ),

        "credit_profiles": len(
            INDEXES["direction"].get("CREDIT", ())
        ),

        "multi_category_groups": sum(
            len({
                merchant.category
                for merchant in profiles
            }) > 1
            for profiles in INDEXES["group"].values()
        ),

        "ambiguous_merchant_aliases": sum(
            len({
                merchant.category
                for merchant in profiles
            }) > 1
            for profiles in INDEXES["alias"].values()
        ),
    }


# --------------------------------------------------
# INTEGRATED VALIDATION
# --------------------------------------------------

def validate_engine():

    validate_expansion()
    validate_context_vocabulary()

    stats = get_vocabulary_statistics()

    required = {
        (category.name, subcategory)
        for category in CATEGORIES
        for subcategory in category.subcategories
    }

    if set(INDEXES["subcategory"]) != required:
        raise ValueError(
            "Incomplete taxonomy coverage."
        )

    if stats["merchant_profiles"] != len(INDEXES["id"]):
        raise ValueError(
            "Duplicate merchant identifiers."
        )

    if stats["merchant_groups"] < 500:
        raise ValueError(
            "Insufficient merchant groups."
        )

    if stats["unique_aliases"] < 2000:
        raise ValueError(
            "Insufficient merchant aliases."
        )

    if stats["unique_context_phrases"] < 1000:
        raise ValueError(
            "Insufficient context phrases."
        )

    for merchant in MERCHANTS:

        compatible = get_compatible_contexts(
            merchant
        )

        if not compatible:
            raise ValueError(
                f"No compatible contexts: "
                f"{merchant.merchant_id}"
            )

        for context in compatible:

            if (
                context.category != merchant.category
                or context.subcategory != merchant.subcategory
            ):
                raise ValueError(
                    "Context taxonomy mismatch."
                )

            if merchant.transaction_type.value == "CREDIT":

                if context.text.startswith(
                    ("payment for ", "towards ")
                ):
                    raise ValueError(
                        "Invalid credit context wrapper."
                    )

    return stats


validate_engine()

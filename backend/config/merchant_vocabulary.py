
"""Unified merchant vocabulary for FinSense AI 2.0."""

from collections import defaultdict

from backend.config.categories import CATEGORIES
from backend.config.merchant_catalog import MERCHANT_CATALOG
from backend.config.merchant_extensions import EXTENDED_MERCHANTS
from backend.config.merchant_schema import normalize_alias


VOCABULARY_VERSION = "2.0.0"

ALL_MERCHANTS = (
    *MERCHANT_CATALOG,
    *EXTENDED_MERCHANTS,
)


def get_merchants_by_category(category):
    return tuple(
        merchant
        for merchant in ALL_MERCHANTS
        if merchant.category == category
    )


def get_merchants_by_subcategory(category, subcategory):
    return tuple(
        merchant
        for merchant in ALL_MERCHANTS
        if merchant.category == category
        and merchant.subcategory == subcategory
    )


def build_alias_index():
    index = defaultdict(list)

    for merchant in ALL_MERCHANTS:
        for alias in merchant.normalized_aliases:
            index[alias].append(merchant)

    return {
        alias: tuple(profiles)
        for alias, profiles in index.items()
    }


def lookup_merchant(alias):
    return ALIAS_INDEX.get(
        normalize_alias(alias),
        (),
    )


def validate_vocabulary():

    ids = [m.merchant_id for m in ALL_MERCHANTS]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate merchant IDs detected.")

    required = {
        (category.name, subcategory)
        for category in CATEGORIES
        for subcategory in category.subcategories
    }

    covered = {
        (m.category, m.subcategory)
        for m in ALL_MERCHANTS
    }

    missing = required - covered

    if missing:
        raise ValueError(
            f"Missing subcategories: {sorted(missing)}"
        )

    for alias, profiles in ALIAS_INDEX.items():

        groups = {
            merchant.merchant_group
            for merchant in profiles
        }

        if len(groups) > 1:
            raise ValueError(
                f"Alias conflict: {alias} -> {groups}"
            )


ALIAS_INDEX = build_alias_index()

validate_vocabulary()

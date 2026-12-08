
"""Deterministic synthetic merchant expansion for FinSense AI 2.0."""

import random
from collections import defaultdict

from backend.config.categories import CATEGORIES

from backend.config.merchant_catalog import (
    create_merchant,
    slugify,
)

from backend.config.merchant_vocabulary import (
    ALL_MERCHANTS as BASE_MERCHANTS,
)

from backend.config.merchant_schema import normalize_alias


EXPANSION_VERSION = "2.0.0"

RANDOM_SEED = 42

MERCHANTS_PER_SUBCATEGORY = 5


# Fictional brand-name components.
BRAND_PREFIXES = (
    "Avenora", "Velmora", "Noventra", "Elvanta",
    "Orvella", "Zenvora", "Miravex", "Solvanta",
    "Trivora", "Nexlora", "Arvessa", "Virella",
    "Lumetra", "Corvanta", "Merovia", "Avirex",
    "Trevona", "Calvora", "Zenliva", "Orevanta",
    "Almora", "Brivanta", "Cirevia", "Delvora",
    "Evontra", "Ferovia", "Galvessa", "Helvora",
    "Irevanta", "Joventra", "Kelvora", "Livessa",
)

BRAND_SUFFIXES = (
    "Vista", "Point", "Bridge", "Square",
    "Valley", "Central", "Crest", "Horizon",
    "Park", "Plaza", "Heights", "Hub",
    "Corner", "Circle", "Bay", "Grove",
    "Nest", "Peak", "Gate", "Field",
)


# Category-specific business descriptors.
BUSINESS_DESCRIPTORS = {
    "Food & Dining": (
        "Kitchen", "Bistro", "Foods", "Dining",
        "Eatery",
    ),
    "Travel & Transport": (
        "Mobility", "Transit", "Journeys",
        "Travel", "Express",
    ),
    "EMI & Loans": (
        "Finance", "Credit", "Lending",
        "Capital", "Financial Services",
    ),
    "Investment": (
        "Investments", "Wealth", "Securities",
        "Asset Management", "Capital",
    ),
    "Shopping": (
        "Retail", "Stores", "Mart",
        "Commerce", "Collections",
    ),
    "Groceries": (
        "Fresh", "Market", "Grocers",
        "Daily Needs", "Essentials",
    ),
    "Healthcare": (
        "Health", "Medical", "Care",
        "Wellness", "Clinic",
    ),
    "Education": (
        "Academy", "Learning", "Institute",
        "Education", "Scholars",
    ),
    "Entertainment": (
        "Events", "Media", "Recreation",
        "Entertainment", "Arena",
    ),
    "Utilities": (
        "Utilities", "Services", "Networks",
        "Supply", "Connect",
    ),
    "Rent & Housing": (
        "Properties", "Residency", "Homes",
        "Housing", "Estates",
    ),
    "Salary & Income": (
        "Technologies", "Solutions", "Systems",
        "Enterprises", "Consulting",
    ),
    "Insurance": (
        "Assurance", "Insurance", "Protection",
        "Coverage", "Risk Services",
    ),
    "Subscriptions": (
        "Digital", "Premium", "Online",
        "Membership", "Platforms",
    ),
    "Fuel": (
        "Energy", "Fuel", "Petro",
        "Power", "Charging",
    ),
    "Personal Care": (
        "Beauty", "Wellness", "Studio",
        "Lifestyle", "Care",
    ),
    "Transfers": (
        "Contact", "Account", "Beneficiary",
        "Recipient", "Sender",
    ),
    "Cash Withdrawal": (
        "Bank", "ATM Services", "Cash Services",
        "Banking", "Financial Services",
    ),
    "Refunds": (
        "Commerce", "Retail", "Services",
        "Payments", "Marketplace",
    ),
    "Bank Charges": (
        "Bank", "Banking", "Financial Services",
        "Credit Services", "Finance",
    ),
}


def build_subcategory_index():
    """Index existing profiles by category and subcategory."""

    index = defaultdict(list)

    for merchant in BASE_MERCHANTS:
        key = (
            merchant.category,
            merchant.subcategory,
        )

        index[key].append(merchant)

    return index


def generate_merchant_name(
    rng,
    category,
    used_names,
):
    """Generate a unique fictional merchant name."""

    descriptors = BUSINESS_DESCRIPTORS[category]

    for _ in range(10000):

        prefix = rng.choice(BRAND_PREFIXES)
        suffix = rng.choice(BRAND_SUFFIXES)
        descriptor = rng.choice(descriptors)

        brand = f"{prefix} {suffix}"

        # Reserve the short brand alias as well as
        # the complete canonical name.
        name = f"{brand} {descriptor}"

        normalized_name = normalize_alias(name)
        normalized_brand = normalize_alias(brand)

        if (
            normalized_name not in used_names
            and normalized_brand not in used_names
        ):
            used_names.add(normalized_name)
            used_names.add(normalized_brand)

            return name, brand

    raise RuntimeError(
        "Unable to generate a unique merchant name."
    )


def generate_aliases(name, brand):
    """Generate synthetic bank narration aliases."""

    candidates = (
        name.upper(),
        brand.upper(),
        f"{brand.upper()} ONLINE",
        f"{brand.upper()} SERVICES",
        name.upper().replace(" ", ""),
    )

    unique = {}

    for alias in candidates:
        normalized = normalize_alias(alias)
        unique.setdefault(normalized, alias)

    return tuple(unique.values())


def generate_amount_range(rng, reference):
    """Vary illustrative amount ranges reproducibly."""

    minimum = max(
        1,
        round(
            reference.min_amount
            * rng.uniform(0.75, 1.25)
        ),
    )

    maximum = max(
        minimum,
        round(
            reference.max_amount
            * rng.uniform(0.80, 1.20)
        ),
    )

    return minimum, maximum


def generate_expanded_merchants(
    seed=RANDOM_SEED,
    merchants_per_subcategory=MERCHANTS_PER_SUBCATEGORY,
):
    """Generate reproducible fictional merchant profiles."""

    if merchants_per_subcategory < 1:
        raise ValueError(
            "merchants_per_subcategory must be positive."
        )

    rng = random.Random(seed)

    index = build_subcategory_index()

    used_names = {
        alias
        for merchant in BASE_MERCHANTS
        for alias in merchant.normalized_aliases
    }

    used_groups = {
        merchant.merchant_group
        for merchant in BASE_MERCHANTS
    }

    generated = []

    for category in CATEGORIES:

        for subcategory in category.subcategories:

            key = (category.name, subcategory)

            references = index.get(key)

            if not references:
                raise ValueError(
                    f"No reference profile for {key}"
                )

            for position in range(
                merchants_per_subcategory
            ):

                # Cycle through available reference profiles.
                reference = references[
                    position % len(references)
                ]

                while True:

                    name, brand = generate_merchant_name(
                        rng,
                        category.name,
                        used_names,
                    )

                    group = slugify(name)

                    aliases = generate_aliases(
                        name,
                        brand,
                    )

                    normalized_aliases = {
                        normalize_alias(alias)
                        for alias in aliases
                    }

                    own_names = {
                        normalize_alias(name),
                        normalize_alias(brand),
                    }

                    conflicts = (
                        normalized_aliases
                        & (used_names - own_names)
                    )

                    if (
                        group not in used_groups
                        and not conflicts
                    ):
                        break

                used_names.update(normalized_aliases)
                used_groups.add(group)

                minimum, maximum = (
                    generate_amount_range(
                        rng,
                        reference,
                    )
                )

                profile = create_merchant(
                    name=name,
                    category=category.name,
                    subcategory=subcategory,
                    keywords=reference.keywords,
                    min_amount=minimum,
                    max_amount=maximum,
                    aliases=aliases,
                    payment_modes=tuple(
                        mode.value
                        for mode in reference.payment_modes
                    ),
                    direction=reference.transaction_type.value,
                    group=group,
                    fictional=True,
                )

                generated.append(profile)

    return tuple(generated)


GENERATED_MERCHANTS = generate_expanded_merchants()


EXPANDED_MERCHANTS = (
    *BASE_MERCHANTS,
    *GENERATED_MERCHANTS,
)


def validate_expansion():
    """Validate the expanded merchant vocabulary."""

    ids = [
        merchant.merchant_id
        for merchant in EXPANDED_MERCHANTS
    ]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate merchant IDs.")

    groups = {
        merchant.merchant_group
        for merchant in EXPANDED_MERCHANTS
    }

    if len(groups) < 500:
        raise ValueError(
            "Merchant group target not achieved."
        )

    generated_groups = {
        merchant.merchant_group
        for merchant in GENERATED_MERCHANTS
    }

    if len(generated_groups) != len(
        GENERATED_MERCHANTS
    ):
        raise ValueError(
            "Duplicate generated merchant groups."
        )

    alias_groups = defaultdict(set)

    for merchant in EXPANDED_MERCHANTS:

        for alias in merchant.normalized_aliases:

            alias_groups[alias].add(
                merchant.merchant_group
            )

    conflicts = {
        alias: groups
        for alias, groups in alias_groups.items()
        if len(groups) > 1
    }

    if conflicts:
        raise ValueError(
            f"Cross-group alias conflicts: {conflicts}"
        )

    coverage = defaultdict(int)

    for merchant in GENERATED_MERCHANTS:

        key = (
            merchant.category,
            merchant.subcategory,
        )

        coverage[key] += 1

        if not merchant.is_fictional:
            raise ValueError(
                "Generated merchants must be fictional."
            )

    for category in CATEGORIES:

        for subcategory in category.subcategories:

            key = (
                category.name,
                subcategory,
            )

            if coverage[key] != MERCHANTS_PER_SUBCATEGORY:
                raise ValueError(
                    f"Incorrect expansion coverage: {key}"
                )


validate_expansion()

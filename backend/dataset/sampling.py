"""Merchant and contextual narration sampling."""

from dataclasses import dataclass

from backend.config.dataset_config import (
    DATASET_CONFIG,
    get_narration_probabilities,
)

from backend.config.vocabulary_engine import (
    get_merchants,
    get_compatible_contexts,
)


AMBIGUOUS_CONTEXTS = (
    "online payment",
    "bank transaction",
    "fund movement",
    "mobile transaction",
    "digital payment",
    "account entry",
    "processed transaction",
    "payment reference",
    "banking service",
    "electronic transaction",
)


@dataclass(frozen=True)
class SampledContent:
    text: str
    narration_mode: str
    context_family_id: str | None
    merchant_visible: bool
    insufficient_information: bool


def sample_merchant(category, rng, candidates=None):
    profiles = (
        get_merchants(category=category)
        if candidates is None
        else tuple(
            profile for profile in candidates
            if profile.category == category
        )
    )

    if not profiles:
        raise ValueError(
            f"No merchant profiles for {category}"
        )

    subcategories = sorted({
        profile.subcategory for profile in profiles
    })

    selected = rng.choice(subcategories)

    eligible = tuple(
        profile for profile in profiles
        if profile.subcategory == selected
    )

    return rng.choice(eligible)


def sample_content(
    merchant,
    rng,
    config=DATASET_CONFIG,
    allowed_context_families=None,
):
    probabilities = get_narration_probabilities(config)

    mode = rng.choices(
        list(probabilities),
        weights=list(probabilities.values()),
        k=1,
    )[0]

    alias = rng.choice(merchant.normalized_aliases)

    contexts = get_compatible_contexts(merchant)

    if allowed_context_families is not None:
        contexts = tuple(
            context for context in contexts
            if context.family_id in allowed_context_families
        )

    if mode == "ambiguous":
        return SampledContent(
            text=rng.choice(AMBIGUOUS_CONTEXTS),
            narration_mode=mode,
            context_family_id=None,
            merchant_visible=False,
            insufficient_information=True,
        )

    if mode == "merchant_only":
        return SampledContent(
            text=alias,
            narration_mode=mode,
            context_family_id=None,
            merchant_visible=True,
            insufficient_information=False,
        )

    if not contexts:
        raise ValueError(
            f"No eligible contexts for {merchant.merchant_id}"
        )

    context = rng.choice(contexts)

    if mode == "context_only":
        text = context.text
    else:
        text = rng.choice((
            f"{alias} {context.text}",
            f"{context.text} {alias}",
        ))

    return SampledContent(
        text=text,
        narration_mode=mode,
        context_family_id=context.family_id,
        merchant_visible=(mode != "context_only"),
        insufficient_information=False,
    )

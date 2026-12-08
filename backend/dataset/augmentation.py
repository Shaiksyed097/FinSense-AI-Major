"""Controlled transaction text augmentation."""

import re

from backend.config.dataset_config import DATASET_CONFIG


ABBREVIATIONS = {
    "payment": "pmt",
    "transaction": "txn",
    "transfer": "trf",
    "purchase": "pur",
    "received": "rcvd",
    "credited": "cr",
    "debited": "dr",
    "monthly": "mthly",
    "account": "acct",
    "installment": "inst",
    "electricity": "elec",
    "subscription": "subs",
    "insurance": "ins",
    "investment": "invst",
    "restaurant": "rest",
    "hospital": "hosp",
    "education": "edu",
    "online": "onl",
    "booking": "bkng",
    "recharge": "rchg",
}

NOISE_TERMS = (
    "TXN",
    "BANK REF",
    "PROCESSED",
    "POSTED",
    "CHANNEL",
    "MOBILE",
)


def abbreviate(text, rng):
    def replace(match):
        word = match.group(0)

        if rng.random() < 0.65:
            return ABBREVIATIONS.get(word.lower(), word)

        return word

    return re.sub(r"\b[a-zA-Z]+\b", replace, text)


def introduce_typo(text, rng):
    matches = list(re.finditer(r"[a-zA-Z]{5,}", text))

    if not matches:
        return text

    match = rng.choice(matches)
    word = match.group(0)

    position = rng.randrange(1, len(word) - 1)

    chars = list(word)
    chars[position], chars[position + 1] = (
        chars[position + 1],
        chars[position],
    )

    return (
        text[:match.start()]
        + "".join(chars)
        + text[match.end():]
    )


def augment_text(text, rng, config=DATASET_CONFIG):
    original = text

    if rng.random() < config.abbreviation_probability:
        text = abbreviate(text, rng)

    if rng.random() < config.typo_probability:
        text = introduce_typo(text, rng)

    if rng.random() < config.case_variation_probability:
        style = rng.choice(("upper", "lower", "title"))
        text = getattr(text, style)()

    if rng.random() < config.separator_variation_probability:
        separator = rng.choice(("/", "-", " | ", " "))

        text = re.sub(r"[/|]+", separator, text)

    if rng.random() < config.extra_noise_probability:
        noise = rng.choice(NOISE_TERMS)

        text = rng.choice((
            f"{noise} {text}",
            f"{text} {noise}",
        ))

    if rng.random() < config.truncation_probability:
        if len(text) > 25:
            cut = rng.randint(3, min(12, len(text) // 5))
            text = text[:-cut]

    text = re.sub(r"\s+", " ", text).strip()

    return text if len(text) >= 3 else original

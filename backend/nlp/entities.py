"""Banking metadata and merchant extraction."""

import re
from functools import lru_cache

from backend.config.vocabulary_engine import MERCHANTS
from backend.config.merchant_schema import normalize_alias


PAYMENT_PATTERNS = {
    "NET_BANKING": r"\b(netbanking|net banking|internet banking)\b",
    "BANK_INTERNAL": r"\b(bank internal|internal trf)\b",
    "UPI": r"\bupi\b",
    "NEFT": r"\bneft\b",
    "IMPS": r"\bimps\b",
    "RTGS": r"\brtgs\b",
    "POS": r"\bpos\b",
    "ATM": r"\batm\b",
    "NACH": r"\bnach\b",
    "ACH": r"\bach\b",
    "CARD": r"\bcard\b",
    "CHEQUE": r"\b(cheque|chq)\b",
    "CASH": r"\bcash\b",
    "WALLET": r"\bwallet\b",
}


def extract_payment_mode(text):

    text = normalize_alias(text)

    matches = [
        mode
        for mode, pattern in PAYMENT_PATTERNS.items()
        if re.search(pattern, text)
    ]

    return matches[0] if len(matches) == 1 else None


def extract_direction(text):

    text = normalize_alias(text)

    debit = bool(re.search(
        r"\b(dr|debit|debited)\b", text
    ))

    credit = bool(re.search(
        r"\b(cr|credit|credited)\b", text
    ))

    if debit and not credit:
        return "DEBIT"

    if credit and not debit:
        return "CREDIT"

    return None


@lru_cache(maxsize=1)
def build_merchant_index():

    index = {}

    for merchant in MERCHANTS:

        for alias in merchant.normalized_aliases:

            index.setdefault(
                alias, set()
            ).add(merchant.merchant_group)

    return index


@lru_cache(maxsize=1)
def build_merchant_pattern():

    aliases = sorted(
        build_merchant_index(),
        key=lambda alias: (-len(alias), alias),
    )

    return re.compile(
        r"(?<!\w)(?:"
        + "|".join(re.escape(alias) for alias in aliases)
        + r")(?!\w)"
    )


def extract_merchants(text):

    text = normalize_alias(text)

    index = build_merchant_index()

    matches = []

    for match in build_merchant_pattern().finditer(text):

        alias = match.group(0)

        matches.append({
            "alias": alias,
            "merchant_groups": sorted(index[alias]),
        })

    return matches

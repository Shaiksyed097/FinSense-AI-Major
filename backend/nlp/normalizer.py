"""Production transaction text normalization."""

import re
import unicodedata
from functools import lru_cache


NLP_VERSION = "2.0.0"

ABBREVIATIONS = {
    "pmt": "payment",
    "txn": "transaction",
    "trf": "transfer",
    "pur": "purchase",
    "rcvd": "received",
    "mthly": "monthly",
    "acct": "account",
    "inst": "installment",
    "elec": "electricity",
    "subs": "subscription",
    "ins": "insurance",
    "invst": "investment",
    "rest": "restaurant",
    "hosp": "hospital",
    "edu": "education",
    "onl": "online",
    "bkng": "booking",
    "rchg": "recharge",
}

NOISE_WORDS = {
    "ref", "rrn", "utr", "reference",
    "inr", "rs", "processed", "posted",
    "channel", "mobile", "transaction",
}

REFERENCE_PATTERN = re.compile(
    r"\b(?:ref|rrn|utr|reference)"
    r"\s*[:/#-]?\s*[a-z0-9]*\d[a-z0-9]*\b"
)

NUMBER_PATTERN = re.compile(
    r"\d+(?:[.,]\d+)*"
)


@lru_cache(maxsize=100000)
def normalize_transaction(text):

    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = text.casefold().strip()

    text = REFERENCE_PATTERN.sub(" ", text)

    text = NUMBER_PATTERN.sub(" ", text)

    text = re.sub(r"[^a-z\s]", " ", text)

    tokens = []

    for token in text.split():

        token = ABBREVIATIONS.get(token, token)

        if token not in NOISE_WORDS:
            tokens.append(token)

    return " ".join(tokens)


def tokenize_transaction(text):
    return normalize_transaction(text).split()

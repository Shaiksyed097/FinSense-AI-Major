"""Financial context evidence validation."""

import re
from functools import lru_cache

from backend.config.vocabulary_engine import (
    MERCHANTS,
    CONTEXTS,
)

from backend.nlp.normalizer import normalize_transaction


CONTEXT_VERSION = "1.0.0"


GENERIC_WORDS = {
    "upi", "neft", "imps", "rtgs", "card",
    "dr", "cr", "debit", "credit", "payment",
    "transfer", "online", "received", "sent",
    "bank", "via", "amount", "purchase",
    "successful", "completed", "entry",
    "for", "to", "from", "towards", "pos",
    "ach", "nach", "cash", "money",
    "paid", "pay", "send", "transaction",
    "personal", "merchant", "customer",
    "account", "reference", "mobile",
    "monthly", "daily", "annual",
    "the", "a", "an", "of", "and",
    "my", "your", "our", "his", "her",
    "this", "that", "is", "was", "with",
}


PURPOSE_WORDS = {
    "food", "restaurant", "dining", "lunch",
    "dinner", "breakfast", "snacks", "meal",
    "meals", "pizza", "burger", "biryani",
    "groceries", "grocery", "vegetables",
    "fruits", "milk", "supermarket",
    "petrol", "diesel", "fuel", "cng",
    "rent", "housing", "hostel",
    "college", "school", "tuition", "education",
    "hospital", "medicine", "medical",
    "pharmacy", "healthcare", "doctor",
    "salary", "wages", "payroll",
    "investment", "mutual", "stocks", "sip",
    "emi", "loan", "installment",
    "insurance", "premium",
    "subscription", "subscriptions",
    "electricity", "broadband", "recharge",
    "shopping", "clothing", "clothes",
    "electronics", "footwear",
    "train", "flight", "bus", "cab",
    "taxi", "hotel", "metro", "travel",
    "cinema", "movie", "movies",
    "salon", "haircut", "cosmetics",
    "refund", "withdrawal", "charges",
    "interest", "dividend", "donation",
}


@lru_cache(maxsize=1)
def build_context_index():

    phrases = set()

    for context in CONTEXTS:

        normalized = normalize_transaction(context.text)
        tokens = normalized.split()

        meaningful = set(tokens) & PURPOSE_WORDS

        if meaningful and len(tokens) >= 2:
            phrases.add(normalized)

    return tuple(sorted(phrases))


def evaluate_context(nlp):

    text = nlp["normalized_text"]
    tokens = set(text.split())

    purpose_matches = sorted(tokens & PURPOSE_WORDS)

    description_merchants = nlp.get(
        "merchant_matches", []
    )

    note_merchants = nlp.get(
        "note_merchant_matches", []
    )

    padded_text = f" {text} "

    phrase_matches = [
        phrase
        for phrase in build_context_index()
        if f" {phrase} " in padded_text
    ]

    has_merchant = bool(
        description_merchants or note_merchants
    )

    has_purpose = bool(
        purpose_matches or phrase_matches
    )

    sufficient = has_merchant or has_purpose

    return {
        "sufficient_context": sufficient,
        "merchant_evidence": has_merchant,
        "purpose_evidence": has_purpose,
        "matched_purpose_words": purpose_matches,
        "matched_context_phrases": phrase_matches,
        "context_version": CONTEXT_VERSION,
    }

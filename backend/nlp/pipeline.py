"""Unified NLP preprocessing interface."""

from backend.nlp.normalizer import (
    normalize_transaction,
    NLP_VERSION,
)

from backend.nlp.entities import (
    extract_merchants,
    extract_direction,
    extract_payment_mode,
)


def process_transaction(text):

    normalized = normalize_transaction(text)

    return {
        "original_text": text,
        "normalized_text": normalized,
        "tokens": normalized.split(),
        "word_count": len(normalized.split()),
        "character_count": len(normalized),
        "merchant_matches": extract_merchants(text),
        "detected_direction": extract_direction(text),
        "detected_payment_mode": extract_payment_mode(text),
        "nlp_version": NLP_VERSION,
        "requires_review": not bool(normalized),
    }

"""Unified context-aware NLP preprocessing interface."""

from backend.nlp.normalizer import (
    normalize_transaction,
    NLP_VERSION,
)

from backend.nlp.entities import (
    extract_merchants,
    extract_direction,
    extract_payment_mode,
)

from backend.nlp.spell_corrector import correct_text


CONTEXT_NLP_VERSION = "2.1.0"


def process_transaction(text, payment_note=None):

    if not isinstance(text, str):
        raise TypeError("Transaction text must be a string")

    if payment_note is None:
        payment_note = ""

    if not isinstance(payment_note, str):
        raise TypeError("Payment note must be a string")

    if len(payment_note) > 500:
        raise ValueError("Payment note exceeds 500 characters")

    description_result = correct_text(
        text,
        mode="financial",
    )

    note_result = correct_text(
        payment_note,
        mode="financial",
    )

    corrected_description = description_result["corrected_text"]
    corrected_note = note_result["corrected_text"]

    normalized_description = normalize_transaction(
        corrected_description
    )

    normalized_note = normalize_transaction(
        corrected_note
    )

    normalized = " ".join(
        part for part in (
            normalized_description,
            normalized_note,
        )
        if part
    )

    corrections = [
        {**item, "source": "description"}
        for item in description_result["corrections"]
    ]

    corrections.extend([
        {**item, "source": "payment_note"}
        for item in note_result["corrections"]
    ])

    return {
        "original_text": text,
        "payment_note": payment_note,

        "corrected_text": corrected_description,
        "corrected_payment_note": corrected_note,

        "normalized_description": normalized_description,
        "normalized_payment_note": normalized_note,
        "normalized_text": normalized,

        "tokens": normalized.split(),
        "word_count": len(normalized.split()),
        "character_count": len(normalized),

        "merchant_matches": extract_merchants(
            corrected_description
        ),

        "note_merchant_matches": extract_merchants(
            corrected_note
        ),

        "detected_direction": extract_direction(text),
        "detected_payment_mode": extract_payment_mode(text),

        "spelling_corrections": corrections,
        "correction_count": len(corrections),
        "was_corrected": bool(corrections),
        "payment_note_used": bool(normalized_note),

        "nlp_version": NLP_VERSION,
        "context_nlp_version": CONTEXT_NLP_VERSION,

        "requires_review": not bool(normalized),
    }

"""Domain-aware spelling correction for FinSense AI."""

import re
from collections import defaultdict
from functools import lru_cache

from rapidfuzz.distance import DamerauLevenshtein
from spellchecker import SpellChecker

from backend.config.vocabulary_engine import MERCHANTS, CONTEXTS
from backend.nlp.normalizer import ABBREVIATIONS


SPELL_VERSION = "4.1.0"

PROTECTED_WORDS = {
    "upi", "neft", "imps", "rtgs", "atm",
    "pos", "ach", "nach", "emi", "sip",
    "sbi", "hdfc", "icici", "axis", "inr",
    "usd", "ifsc", "utr", "rrn", "pan",
    "gst", "dr", "cr", "id", "otp",
    "rahul", "kumar", "syed", "shaik",
    *ABBREVIATIONS.keys(),
}

FINANCIAL_TERMS = {
    "account", "accounts", "savings", "current",
    "balance", "transaction", "transactions",
    "payment", "payments", "monthly", "spending",
    "expense", "expenses", "financial", "finance",
    "salary", "income", "investment", "insurance",
    "subscription", "subscriptions", "electricity",
    "hospital", "medicine", "education", "college",
    "fees", "food", "delivery", "shopping",
    "restaurant", "petrol", "diesel", "fuel",
    "rent", "housing", "groceries", "transfer",
    "withdrawal", "deposit", "received",
    "refund", "budget", "forecast", "anomaly",
    "recurring", "credit", "debit", "bank",
    "swiggy", "zomato", "amazon", "netflix",
    "zerodha", "phonepe", "paytm",
}

TOKEN_PATTERN = re.compile(
    r"https?://[^\s]+"
    r"|[\w.+-]+@[\w.-]+"
    r"|[A-Za-z0-9_]+(?:[-'][A-Za-z0-9_]+)*"
)


@lru_cache(maxsize=1)
def build_vocabulary():

    domain_words = set(FINANCIAL_TERMS)
    known_words = set(PROTECTED_WORDS)

    for merchant in MERCHANTS:

        for alias in merchant.normalized_aliases:
            words = re.findall(r"[a-z]+", alias)
            known_words.update(words)

            if not merchant.is_fictional and len(words) == 1:
                domain_words.update(words)

        for keyword in merchant.keywords:
            known_words.update(
                re.findall(r"[a-z]+", keyword.casefold())
            )

    for context in CONTEXTS:
        known_words.update(
            re.findall(r"[a-z]+", context.text.casefold())
        )


    known_words.update(domain_words)

    by_length = defaultdict(list)

    for word in sorted(domain_words):
        if len(word) >= 4:
            by_length[len(word)].append(word)

    return known_words, dict(by_length)


@lru_cache(maxsize=1)
def get_english_dictionary():

    return SpellChecker(distance=2)



@lru_cache(maxsize=20000)
def suggest_word(word, mode="financial"):

    if mode not in {"financial", "general"}:
        raise ValueError("Unsupported spelling mode")

    word = word.casefold()

    if (
        not word.isascii()
        or not word.isalpha()
        or word in PROTECTED_WORDS
        or len(word) < 3
        or len(word) > 40
    ):
        return word, None

    known_words, by_length = build_vocabulary()
    english = get_english_dictionary()

    if word in known_words or word in english:
        return word, None

    candidates = []

    max_distance = 1 if len(word) <= 3 else 3

    for length in range(
        max(3, len(word) - max_distance),
        len(word) + max_distance + 1,
    ):

        for candidate in by_length.get(length, ()):

            distance = DamerauLevenshtein.distance(
                word,
                candidate,
                score_cutoff=max_distance,
            )

            if distance > max_distance:
                continue

            similarity = (
                DamerauLevenshtein.normalized_similarity(
                    word,
                    candidate,
                )
            )

            # Recognize shortened financial words dynamically.
            iterator = iter(candidate)

            subsequence = all(
                any(char == item for item in iterator)
                for char in word
            )

            abbreviation = (
                len(word) >= 4
                and candidate.startswith(word[0])
                and subsequence
                and len(candidate) - len(word) <= 3
            )

            if abbreviation:
                similarity = max(similarity, 0.82)

            if similarity >= 0.60:

                candidates.append((
                    similarity,
                    distance,
                    candidate,
                ))

    candidates.sort(
        key=lambda item: (-item[0], item[1], item[2])
    )

    if candidates:

        best = candidates[0]

        margin = (
            best[0] - candidates[1][0]
            if len(candidates) > 1
            else 1.0
        )

        reliable = (
            best[1] == 1 and margin >= 0.04
        ) or (
            len(word) >= 4
            and best[0] >= 0.80
            and margin >= 0.08
        )

        if reliable:
            return best[2], "DYNAMIC_DOMAIN_CORRECTION"

        # Preserve ambiguous domain words.
        return word, None

    if mode == "general":

        # Use the dictionary to generate candidates dynamically.
        options = english.candidates(word) or set()

        ranked = []

        for candidate in options:

            distance = DamerauLevenshtein.distance(
                word, candidate
            )

            similarity = (
                DamerauLevenshtein.normalized_similarity(
                    word, candidate
                )
            )

            if distance <= 2 and similarity >= 0.65:

                ranked.append((
                    distance,
                    english.word_frequency[candidate],
                    candidate,
                ))

        ranked.sort(
            key=lambda item: (item[0], -item[1], item[2])
        )

        if ranked:

            best = ranked[0]

            same_distance = [
                item for item in ranked
                if item[0] == best[0]
            ]

            if (
                len(same_distance) == 1
                or best[1] >= 5 * same_distance[1][1]
            ):
                return best[2], "DYNAMIC_ENGLISH_CORRECTION"

    return word, None


def preserve_case(original, corrected):

    if original.isupper():
        return corrected.upper()

    if original.istitle():
        return corrected.capitalize()

    return corrected


def _correct_words(text, mode="financial"):

    if not isinstance(text, str):
        raise TypeError("Text must be a string")

    if mode not in {"financial", "general"}:
        raise ValueError("Unsupported spelling mode")

    corrections = []

    def replace(match):

        original = match.group(0)

        if not original.isalpha():
            return original

        # Preserve tokens embedded in identifiers.
        start, end = match.span()

        if (
            (start > 0 and text[start - 1] in "@._")
            or (end < len(text) and text[end] in "@_")
        ):
            return original

        corrected, method = suggest_word(
            original.casefold(),
            mode,
        )

        if corrected == original.casefold():
            return original

        corrected = preserve_case(original, corrected)

        corrections.append({
            "original": original,
            "corrected": corrected,
            "method": method,
            "start": start,
            "end": end,
        })

        return corrected

    corrected_text = TOKEN_PATTERN.sub(replace, text)

    return {
        "original_text": text,
        "corrected_text": corrected_text,
        "corrections": corrections,
        "correction_count": len(corrections),
        "was_corrected": bool(corrections),
        "spell_version": SPELL_VERSION,
    }


def correct_text(text, mode="financial"):

    from backend.nlp.entity_spell import correct_entities

    if not isinstance(text, str):
        raise TypeError("Text must be a string")

    if mode not in {"financial", "general"}:
        raise ValueError("Unsupported spelling mode")

    entity_result = {"corrected_text": text}

    word_result = _correct_words(
        entity_result["corrected_text"],
        mode=mode,
    )

    corrected = word_result["corrected_text"]

    original_tokens = list(TOKEN_PATTERN.finditer(text))
    corrected_tokens = list(TOKEN_PATTERN.finditer(corrected))

    corrections = []

    if len(original_tokens) == len(corrected_tokens):

        for before, after in zip(
            original_tokens,
            corrected_tokens,
        ):

            if before.group() != after.group():

                corrections.append({
                    "original": before.group(),
                    "corrected": after.group(),
                    "method": "HYBRID_LOCAL_CORRECTION",
                    "start": before.start(),
                    "end": before.end(),
                })

    elif text != corrected:

        corrections.append({
            "original": text,
            "corrected": corrected,
            "method": "HYBRID_LOCAL_CORRECTION",
            "start": 0,
            "end": len(text),
        })

    return {
        "original_text": text,
        "corrected_text": corrected,
        "corrections": corrections,
        "correction_count": len(corrections),
        "was_corrected": corrected != text,
        "spell_version": SPELL_VERSION,
    }

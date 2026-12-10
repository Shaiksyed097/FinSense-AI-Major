"""Conservative financial entity spelling correction."""

import re

from functools import lru_cache

from rapidfuzz.distance import DamerauLevenshtein

from backend.config.vocabulary_engine import MERCHANTS


@lru_cache(maxsize=1)
def build_entity_index():

    aliases = set()

    for merchant in MERCHANTS:

        if merchant.is_fictional:
            continue

        aliases.update(
            merchant.normalized_aliases
        )

        aliases.add(
            merchant.canonical_name.casefold()
        )

    # Derive abbreviated bank names from existing aliases.
    for merchant in MERCHANTS:

        if merchant.is_fictional:
            continue

        if "bank" in merchant.canonical_name.casefold():

            for alias in merchant.normalized_aliases:

                if alias.isalpha() and 2 <= len(alias) <= 5:
                    aliases.add(f"{alias} bank")

    return tuple(sorted(aliases))


def correct_entities(text):

    matches = list(
        re.finditer(r"[A-Za-z]+", text)
    )

    aliases = build_entity_index()

    corrections = []
    occupied = set()

    for size in range(5, 0, -1):

        for start in range(len(matches) - size + 1):

            indexes = set(range(start, start + size))

            if indexes & occupied:
                continue

            selected = matches[start:start + size]

            left = selected[0].start()
            right = selected[-1].end()

            original = text[left:right]

            if not re.fullmatch(
                r"[A-Za-z]+(?: +[A-Za-z]+)*",
                original,
            ):
                continue

            if (
                left > 0
                and (
                    text[left - 1].isalnum()
                    or text[left - 1] in "@._/-"
                )
            ):
                continue

            if (
                right < len(text)
                and (
                    text[right].isalnum()
                    or text[right] in "@_/-"
                )
            ):
                continue

            phrase = original.casefold()

            if phrase in aliases:
                occupied.update(indexes)
                continue

            if size == 1 and len(phrase) < 5:
                continue

            candidates = []

            for alias in aliases:

                if len(alias.split()) != size:
                    continue

                distance = DamerauLevenshtein.distance(
                    phrase, alias
                )

                similarity = (
                    DamerauLevenshtein.normalized_similarity(
                        phrase, alias
                    )
                )

                if size == 1:

                    accepted = (
                        distance <= 2
                        and similarity >= 0.65
                    )

                else:

                    accepted = (
                        distance <= max(2, size)
                        and similarity >= 0.70
                    )

                if accepted:

                    candidates.append((
                        similarity,
                        alias,
                    ))

            candidates.sort(
                key=lambda item: (-item[0], item[1])
            )

            if not candidates:
                continue

            score, best = candidates[0]

            if (
                len(candidates) > 1
                and score - candidates[1][0] < 0.08
            ):
                continue

            corrections.append({
                "original": original,
                "corrected": best,
                "method": "FINANCIAL_ENTITY_MATCH",
                "start": left,
                "end": right,
            })

            occupied.update(indexes)

    corrected = text

    for item in sorted(
        corrections,
        key=lambda item: item["start"],
        reverse=True,
    ):

        corrected = (
            corrected[:item["start"]]
            + item["corrected"]
            + corrected[item["end"]:]
        )

    return {
        "original_text": text,
        "corrected_text": corrected,
        "corrections": corrections,
        "correction_count": len(corrections),
        "was_corrected": bool(corrections),
    }

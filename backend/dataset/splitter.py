"""Leakage-aware transaction normalization and splitting."""

import random
import re
from collections import defaultdict


def normalize_for_audit(text):
    text = str(text).casefold()

    # Remove numeric references and transaction amounts.
    text = re.sub(r"\d+(?:[.,]\d+)*", " ", text)

    text = re.sub(r"[^a-z\s]", " ", text)

    noise = (
        r"\b(upi|neft|imps|rtgs|pos|atm|ach|nach|"
        r"card|netbanking|wallet|dr|cr|txn|ref|"
        r"rrn|utr|inr|rs|bank|processed|posted|"
        r"channel|mobile|entry)\b"
    )

    text = re.sub(noise, " ", text)

    return re.sub(r"\s+", " ", text).strip()


def assign_splits(rows, targets, seed=42):
    """Keep identical normalized narrations together."""

    if sum(targets.values()) != len(rows):
        raise ValueError("Split targets do not match dataset size")

    rng = random.Random(seed)

    groups = defaultdict(list)

    for row in rows:
        groups[row["cleaned_text"]].append(row)

    grouped_rows = list(groups.values())

    rng.shuffle(grouped_rows)

    grouped_rows.sort(key=len, reverse=True)

    counts = {name: 0 for name in targets}

    for group in grouped_rows:

        selected = max(
            targets,
            key=lambda name: (
                (targets[name] - counts[name])
                / max(targets[name], 1)
            ),
        )

        for row in group:
            row["split"] = selected

        counts[selected] += len(group)

    return rows

"""Intent-based financial context selection."""

from backend.genai.fact_verifier import ALLOWED_GROUPS


def select_relevant_facts(intent, facts):

    if intent not in ALLOWED_GROUPS:
        raise ValueError("Unsupported financial intent")

    groups = ALLOWED_GROUPS[intent]

    selected = [
        fact
        for fact in facts
        if fact.group in groups
    ]

    if intent == "SUMMARY":

        core = [
            fact for fact in selected
            if fact.group in {
                "summary", "income", "cash_flow"
            }
        ]

        categories = [
            fact for fact in selected
            if fact.group == "category"
        ][:10]

        return core + categories

    if intent == "MONTHLY_ANALYSIS":

        # Most recent six observed months.
        return selected[-18:]

    if intent == "CATEGORY_ANALYSIS":

        return selected[:24]

    return selected

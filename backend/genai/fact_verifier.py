"""Verify model-selected financial facts."""

from backend.genai.schemas import (
    InsightPlan,
    InsightType,
    ActionType,
)


ACTION_MESSAGES = {

    ActionType.REVIEW_EXPENSES:
        "Review your major debit categories.",

    ActionType.TRACK_MONTHLY_CASH_FLOW:
        "Track monthly credits and debits regularly.",

    ActionType.REVIEW_RECURRING_PAYMENTS:
        "Review recurring payments for unnecessary charges.",

    ActionType.CREATE_BUDGET:
        "Consider creating a monthly budget.",

    ActionType.PROVIDE_MORE_DATA:
        "Provide additional relevant financial data.",
}


ALLOWED_GROUPS = {

    InsightType.SUMMARY: {
        "summary", "income", "cash_flow",
        "category", "monthly",
    },

    InsightType.CASH_FLOW: {
        "cash_flow",
    },

    InsightType.CATEGORY_ANALYSIS: {
        "category", "cash_flow",
    },

    InsightType.MONTHLY_ANALYSIS: {
        "monthly",
    },

    InsightType.INCOME_ANALYSIS: {
        "income", "cash_flow",
    },

    InsightType.ANOMALY_ANALYSIS: {
        "anomaly",
    },

    InsightType.RECURRING_ANALYSIS: {
        "recurring",
    },

    InsightType.FORECAST_ANALYSIS: {
        "forecast",
    },

    InsightType.INSUFFICIENT_DATA: set(),
}


def verify_plan(plan, facts, expected_intent):

    if plan.insight_type.value not in {
        expected_intent,
        "INSUFFICIENT_DATA",
    }:
        raise ValueError("Unexpected insight type")

    registry = {
        fact.fact_id: fact
        for fact in facts
    }

    if len(plan.fact_ids) != len(set(plan.fact_ids)):
        raise ValueError("Duplicate fact references")

    if plan.insight_type == InsightType.INSUFFICIENT_DATA:

        if plan.fact_ids:
            raise ValueError("Unexpected fact references")

        if any(
            action != ActionType.PROVIDE_MORE_DATA
            for action in plan.actions
        ):
            raise ValueError("Unexpected action")

        return []

    if not plan.fact_ids:
        raise ValueError("No supporting financial facts")

    verified = []

    for fact_id in plan.fact_ids:

        if fact_id not in registry:
            raise ValueError("Unknown financial fact")

        fact = registry[fact_id]

        if fact.group not in ALLOWED_GROUPS[
            plan.insight_type
        ]:
            raise ValueError("Irrelevant financial fact")

        verified.append(fact)

    return verified


def render_response(plan, verified_facts):

    lines = []

    if plan.insight_type == InsightType.INSUFFICIENT_DATA:

        lines.append(
            "The available financial context is "
            "insufficient for this question."
        )

    for fact in verified_facts:

        if fact.unit == "INR":

            value = f"INR {fact.value:,.2f}"

        elif fact.unit == "PERCENT":

            value = f"{fact.value:.2f}%"

        else:

            value = f"{fact.value:,.0f}"

        lines.append(
            f"{fact.label}: {value}"
        )

    actions = [

        ACTION_MESSAGES[action]

        for action in dict.fromkeys(plan.actions)
    ]

    return {

        "insight_type": plan.insight_type.value,

        "answer": "\n".join(lines),

        "supporting_facts": [
            fact.model_dump(mode="json")
            for fact in verified_facts
        ],

        "suggested_actions": actions,
    }

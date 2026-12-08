"""Grounded financial assistant orchestration."""

from backend.genai.config import get_settings

from backend.genai.advanced_context import (
    ADVANCED_INTENTS,
    build_advanced_context,
)

from backend.genai.context_selector import (
    select_relevant_facts,
)

from backend.genai.context_builder import (
    build_financial_context,
)

from backend.genai.security import (
    screen_question,
    classify_question,
)

from backend.genai.prompts import (
    SYSTEM_PROMPT,
    build_prompt,
)

from backend.genai.schemas import InsightPlan

from backend.genai.fact_verifier import (
    verify_plan,
    render_response,
    ALLOWED_GROUPS,
)

from backend.genai.model_router import route_request


def deterministic_plan(intent, facts):

    groups = ALLOWED_GROUPS[intent]

    eligible = [
        fact
        for fact in facts
        if fact.group in groups
    ]

    if intent == "MONTHLY_ANALYSIS":

        selected = [
            fact.fact_id
            for fact in eligible[-9:]
        ]

    else:

        selected = [
            fact.fact_id
            for fact in eligible[:10]
        ]

    if not selected:

        return InsightPlan(

            insight_type="INSUFFICIENT_DATA",

            fact_ids=[],

            actions=["PROVIDE_MORE_DATA"],
        )

    return InsightPlan(

        insight_type=intent,

        fact_ids=selected,

        actions=[{
            "ANOMALY_ANALYSIS": "REVIEW_EXPENSES",
            "RECURRING_ANALYSIS": "REVIEW_RECURRING_PAYMENTS",
            "FORECAST_ANALYSIS": "CREATE_BUDGET",
        }.get(intent, "TRACK_MONTHLY_CASH_FLOW")],
    )


def financial_assistant(
    question,
    transactions,
    allow_external=False,
    settings=None,
    gateway=None,
):

    settings = settings or get_settings()

    try:

        question = screen_question(question)

    except (TypeError, ValueError):

        return {

            "status": "INPUT_REJECTED",

            "answer": (
                "The question failed input screening."
            ),

            "provider": None,

            "supporting_facts": [],

            "traces": [],
        }

    intent = classify_question(question)

    facts = build_financial_context(transactions)

    if intent in ADVANCED_INTENTS:

        facts = (
            build_advanced_context(intent, transactions)
            if facts else []
        )

    plan = None
    verified = []
    traces = []

    provider = None

    model = None

    response_source = "DETERMINISTIC"

    if (
        allow_external is True
        and settings.enabled
        and facts
        and intent != "INSUFFICIENT_DATA"
    ):

        # The raw question is deliberately not transmitted.

        relevant_facts = select_relevant_facts(
            intent, facts
        )

        prompt = build_prompt(
            intent, relevant_facts
        )

        plan, verified, traces = route_request(

            SYSTEM_PROMPT,

            prompt,

            relevant_facts,

            intent,

            settings=settings,

            gateway=gateway,
        )

        if plan is not None:

            provider = traces[-1]["provider"]

            model = traces[-1]["model"]

            response_source = "GENAI_GROUNDED"

    if plan is None:

        plan = deterministic_plan(intent, facts)

        verified = verify_plan(
            plan, facts, intent
        )

    response = render_response(
        plan, verified
    )

    advanced_limitations = {
        "ANOMALY_ANALYSIS": (
            "Anomaly flags are review recommendations, "
            "not evidence of confirmed fraud."
        ),
        "RECURRING_ANALYSIS": (
            "Recurring patterns are historical estimates, "
            "not guaranteed future payments."
        ),
        "FORECAST_ANALYSIS": (
            "Three-month debit forecasts assume complete "
            "monthly statements. Historical one-step MAE "
            "is not a prediction interval."
        ),
    }

    if intent in advanced_limitations:

        response["answer"] += (
            "\n\n" + advanced_limitations[intent]
        )

    return {

        "status": "SUCCESS",

        "response_source": response_source,

        "provider": provider,

        "model": model,

        "external_processing_allowed":
            allow_external is True,

        **response,

        "traces": traces,

        "reported_total_tokens": sum(

            trace.get("total_tokens") or 0

            for trace in traces
        ),

        "limitations": [

            "Based on supplied transaction data.",

            "Account debits are not necessarily consumption expenses.",

            "External model usage may be incomplete.",

            "Not a substitute for professional financial advice.",
        ],
    }

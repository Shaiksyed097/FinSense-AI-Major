"""Application-facing financial assistant service."""

from backend.genai.assistant import financial_assistant
from backend.genai.tracked_gateway import TrackedGateway
from backend.genai.usage_store import UsageStore


def analyze_finances(

    user_id,

    question,

    transactions,

    allow_external=False,

    settings=None,

    store=None,

    gateway=None,
):

    if not isinstance(user_id, str) or not user_id.strip():

        raise ValueError("User identifier required")

    store = (
        store if store is not None
        else UsageStore()
    )

    tracked_gateway = TrackedGateway(

        user_id=user_id,

        store=store,

        gateway=gateway,
    )

    result = financial_assistant(

        question,

        transactions,

        allow_external=allow_external,

        settings=settings,

        gateway=tracked_gateway,
    )

    result["request_id"] = tracked_gateway.request_id

    result["daily_usage"] = store.daily_summary(
        user_id
    )

    result["budget"] = {
        "enabled": tracked_gateway.budget_enabled,
        "user": tracked_gateway.budget.summary(user_id),
    }

    return result

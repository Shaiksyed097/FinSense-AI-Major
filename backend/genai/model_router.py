"""Bounded provider routing and schema validation."""

from pydantic import ValidationError

from backend.genai.budget_manager import BudgetExceeded

from backend.genai.config import get_settings
from backend.genai.gateway import generate_response
from backend.genai.schemas import InsightPlan
from backend.genai.fact_verifier import verify_plan


def route_request(
    system_prompt,
    user_prompt,
    facts,
    intent,
    settings=None,
    gateway=None,
):

    settings = settings or get_settings()

    gateway = gateway or generate_response

    traces = []

    if not settings.enabled:

        return None, [], traces

    for provider in settings.available_providers():

        for attempt in range(
            settings.max_schema_retries + 1
        ):

            trace = {

                "provider": provider,

                "model": settings.get_model(provider),

                "attempt": attempt + 1,
            }

            attempt_prompt = user_prompt

            if attempt > 0:

                attempt_prompt += (
                    "\n\nCORRECTION: The previous response "
                    "failed JSON or financial fact validation. "
                    "Return exactly one valid JSON object. "
                    "Use separate quoted keys and values "
                    "with a colon between them. "
                    "Use only allowed fact IDs and actions. "
                    "Follow the supplied JSON example."
                )

            try:

                result = gateway(
                    provider,
                    system_prompt,
                    attempt_prompt,
                    settings=settings,
                )

            except BudgetExceeded:

                trace.update({

                    "status": "BUDGET_EXCEEDED",

                    "error_type": "BudgetExceeded",
                })

                traces.append(trace)

                return None, [], traces

            except Exception as error:

                trace.update({

                    "status": "PROVIDER_FAILED",

                    "error_type": type(error).__name__,
                })

                traces.append(trace)

                break

            trace.update({

                "latency_seconds":
                    result.latency_seconds,

                "input_tokens":
                    result.input_tokens,

                "output_tokens":
                    result.output_tokens,

                "total_tokens":
                    result.total_tokens,
            })

            try:

                plan = InsightPlan.model_validate_json(
                    result.content
                )

                verified = verify_plan(
                    plan, facts, intent
                )

            except (ValidationError, ValueError) as error:

                trace["status"] = "VALIDATION_FAILED"

                trace["error_type"] = type(error).__name__

                if isinstance(error, ValidationError):

                    trace["validation_codes"] = [
                        item["type"]
                        for item in error.errors()
                    ]

                else:

                    trace["validation_codes"] = [
                        "FACT_VERIFICATION_FAILED"
                    ]

                traces.append(trace)

                continue

            trace["status"] = "SUCCESS"

            traces.append(trace)

            return plan, verified, traces

    return None, [], traces

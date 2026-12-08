"""Budget-controlled provider execution."""

import os

from uuid import uuid4

from backend.genai.gateway import generate_response
from backend.genai.usage_store import UsageStore
from backend.genai.budget_manager import BudgetManager
from backend.genai.token_manager import estimate_request_tokens


class TrackedGateway:

    def __init__(
        self,
        user_id,
        store=None,
        gateway=None,
        budget=None,
    ):

        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("User identifier required")

        self.user_id = user_id

        self.request_id = str(uuid4())

        self.store = (
            store if store is not None
            else UsageStore()
        )

        self.gateway = (
            gateway if gateway is not None
            else generate_response
        )

        self.budget = (

            budget if budget is not None

            else BudgetManager.from_environment(
                self.store.db_path
            )
        )

        self.budget_enabled = (

            os.getenv(
                "GENAI_BUDGET_ENABLED",
                "true",
            ).lower() != "false"
        )

    def __call__(
        self,
        provider,
        system_prompt,
        user_prompt,
        settings,
    ):

        trace = {

            "provider": provider,

            "model": settings.get_model(provider),
        }

        reservation = None

        if self.budget_enabled:

            estimated = estimate_request_tokens(
                system_prompt,
                user_prompt,
            )

            # Conservative allowance for tokenizer differences.
            required = (
                estimated * 2
                + settings.max_output_tokens
            )

            reservation = self.budget.reserve(
                self.user_id,
                required,
            )

        try:

            result = self.gateway(

                provider,

                system_prompt,

                user_prompt,

                settings=settings,
            )

        except Exception:

            if reservation is not None:

                self.budget.settle(
                    reservation,
                    actual_tokens=None,
                )

            trace["status"] = "PROVIDER_FAILED"

            self.store.record(
                self.user_id,
                self.request_id,
                trace,
            )

            raise

        if reservation is not None:

            self.budget.settle(

                reservation,

                actual_tokens=result.total_tokens,
            )

        trace.update({

            "status": "RESPONSE_RECEIVED",

            "input_tokens": result.input_tokens,

            "output_tokens": result.output_tokens,

            "total_tokens": result.total_tokens,

            "latency_seconds": result.latency_seconds,
        })

        self.store.record(

            self.user_id,

            self.request_id,

            trace,
        )

        return result

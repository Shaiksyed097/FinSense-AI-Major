"""Structured GenAI output contracts."""

from enum import Enum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class InsightType(str, Enum):

    SUMMARY = "SUMMARY"
    CASH_FLOW = "CASH_FLOW"
    CATEGORY_ANALYSIS = "CATEGORY_ANALYSIS"
    MONTHLY_ANALYSIS = "MONTHLY_ANALYSIS"
    INCOME_ANALYSIS = "INCOME_ANALYSIS"
    ANOMALY_ANALYSIS = "ANOMALY_ANALYSIS"
    RECURRING_ANALYSIS = "RECURRING_ANALYSIS"
    FORECAST_ANALYSIS = "FORECAST_ANALYSIS"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


class ActionType(str, Enum):

    REVIEW_EXPENSES = "REVIEW_EXPENSES"
    TRACK_MONTHLY_CASH_FLOW = "TRACK_MONTHLY_CASH_FLOW"
    REVIEW_RECURRING_PAYMENTS = "REVIEW_RECURRING_PAYMENTS"
    CREATE_BUDGET = "CREATE_BUDGET"
    PROVIDE_MORE_DATA = "PROVIDE_MORE_DATA"


class FinancialFact(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        allow_inf_nan=False,
    )

    fact_id: str

    label: str

    value: float

    unit: str

    group: str


class InsightPlan(BaseModel):

    model_config = ConfigDict(extra="forbid")

    insight_type: InsightType

    fact_ids: list[str] = Field(
        max_length=10
    )

    actions: list[ActionType] = Field(
        max_length=3
    )


class ProviderResult(BaseModel):

    provider: str

    model: str

    content: str

    latency_seconds: float

    input_tokens: int | None = None

    output_tokens: int | None = None

    total_tokens: int | None = None

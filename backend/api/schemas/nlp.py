"""NLP inference and explainability request schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NLPRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    transaction_text: str = Field(
        min_length=1,
        max_length=2000,
    )


    payment_note: str | None = Field(
        default=None,
        max_length=500,
    )


class PredictionRequest(NLPRequest):

    mode: Literal[
        "svm",
        "distilbert",
        "hybrid",
    ] = "svm"


class ExplanationRequest(NLPRequest):

    top_k: int = Field(
        default=10,
        ge=1,
        le=30,
    )

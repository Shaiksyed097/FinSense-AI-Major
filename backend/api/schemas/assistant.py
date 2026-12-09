"""Grounded financial assistant request schema."""

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class AssistantRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    question: str = Field(
        min_length=1,
        max_length=500,
    )

    allow_external: bool = False

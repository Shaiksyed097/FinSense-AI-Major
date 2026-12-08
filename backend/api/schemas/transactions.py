"""Transaction review request schemas."""

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from backend.config.categories import CATEGORY_NAMES


class ClassificationReviewRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    category: str

    reason: str = Field(
        min_length=3,
        max_length=500,
    )

    @field_validator("category")
    @classmethod
    def validate_category(cls, value):

        if value not in CATEGORY_NAMES:

            raise ValueError("Unsupported category")

        return value

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value):

        value = value.strip()

        if len(value) < 3:

            raise ValueError("Review reason is required")

        return value

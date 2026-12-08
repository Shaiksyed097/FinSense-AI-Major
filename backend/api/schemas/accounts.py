"""Financial account request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class AccountCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=2,
        max_length=120,
    )

    account_type: Literal[
        "SAVINGS",
        "CURRENT",
        "CREDIT_CARD",
        "WALLET",
        "OTHER",
    ] = "SAVINGS"

    currency: Literal["INR"] = "INR"

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value):

        value = " ".join(value.split())

        if len(value) < 2:

            raise ValueError("Invalid account name")

        return value


class AccountResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str

    name: str

    account_type: str

    currency: str

    is_active: bool

    created_at: datetime

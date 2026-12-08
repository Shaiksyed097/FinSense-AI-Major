
"""Merchant vocabulary schema for FinSense AI 2.0."""

import re

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from backend.config.categories import (
    is_valid_category,
    is_valid_subcategory,
    is_valid_direction,
)

from backend.config.transaction_schema import (
    PaymentMode,
    TransactionType,
)


MERCHANT_SCHEMA_VERSION = "2.0.0"


def normalize_alias(text: str) -> str:
    """Normalize merchant aliases for vocabulary comparison."""
    text = text.casefold().strip()
    text = re.sub(r"[\W_]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class MerchantProfile(BaseModel):
    """Validated merchant and transaction-context definition."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        frozen=True,
    )

    merchant_id: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9_]+$",
    )

    canonical_name: str = Field(
        min_length=1,
        max_length=200,
    )

    merchant_group: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9_]+$",
    )

    category: str

    subcategory: str

    transaction_type: TransactionType

    aliases: tuple[str, ...] = Field(
        min_length=1,
    )

    keywords: tuple[str, ...] = Field(
        min_length=1,
    )

    payment_modes: tuple[PaymentMode, ...] = Field(
        min_length=1,
    )

    min_amount: int = Field(gt=0)

    max_amount: int = Field(gt=0)

    is_fictional: bool = False

    @field_validator("aliases", "keywords")
    @classmethod
    def validate_vocabulary(cls, values):
        cleaned = tuple(value.strip() for value in values)

        if any(not normalize_alias(value) for value in cleaned):
            raise ValueError("Empty vocabulary entry detected.")

        normalized = [
            normalize_alias(value)
            for value in cleaned
        ]

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                "Duplicate normalized vocabulary entries."
            )

        return cleaned

    @model_validator(mode="after")
    def validate_profile(self):

        if not is_valid_category(self.category):
            raise ValueError(
                f"Invalid category: {self.category}"
            )

        if not is_valid_subcategory(
            self.category,
            self.subcategory,
        ):
            raise ValueError(
                "Invalid category-subcategory relationship."
            )

        if not is_valid_direction(
            self.category,
            self.transaction_type.value,
        ):
            raise ValueError(
                "Invalid transaction direction."
            )

        if self.category in {
            "Investment",
            "Rent & Housing",
            "Insurance",
        }:
            credit_subcategories = {
                "Redemption",
                "Rental Income",
                "Claim Settlement",
            }

            expected = (
                TransactionType.CREDIT
                if self.subcategory in credit_subcategories
                else TransactionType.DEBIT
            )

            if self.transaction_type != expected:
                raise ValueError(
                    "Invalid subcategory direction."
                )

        if self.min_amount > self.max_amount:
            raise ValueError(
                "Minimum amount exceeds maximum amount."
            )

        if len(self.payment_modes) != len(
            set(self.payment_modes)
        ):
            raise ValueError(
                "Duplicate payment modes detected."
            )

        return self

    @property
    def normalized_aliases(self) -> tuple[str, ...]:
        """Return unique normalized merchant names."""
        values = (
            self.canonical_name,
            *self.aliases,
        )

        return tuple(
            dict.fromkeys(
                normalize_alias(value)
                for value in values
            )
        )

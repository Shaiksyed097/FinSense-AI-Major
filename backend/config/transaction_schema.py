
"""Validated transaction schema for FinSense AI 2.0."""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from backend.config.categories import (
    CATEGORY_TO_ID,
    is_valid_category,
    is_valid_subcategory,
    is_valid_direction,
)


SCHEMA_VERSION = "2.0.0"


class TransactionType(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class PaymentMode(str, Enum):
    UPI = "UPI"
    NEFT = "NEFT"
    IMPS = "IMPS"
    RTGS = "RTGS"
    POS = "POS"
    ATM = "ATM"
    ACH = "ACH"
    NACH = "NACH"
    CARD = "CARD"
    NET_BANKING = "NET_BANKING"
    CHEQUE = "CHEQUE"
    CASH = "CASH"
    WALLET = "WALLET"
    BANK_INTERNAL = "BANK_INTERNAL"
    OTHER = "OTHER"


class DataSource(str, Enum):
    SYNTHETIC = "SYNTHETIC"
    PUBLIC_DATASET = "PUBLIC_DATASET"
    ANONYMIZED_REAL = "ANONYMIZED_REAL"
    MANUAL_EVALUATION = "MANUAL_EVALUATION"


class TransactionRecord(BaseModel):
    """Schema for labeled financial dataset records."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    transaction_id: str = Field(
        min_length=1,
        max_length=100,
    )

    account_id: str = Field(
        min_length=1,
        max_length=100,
    )

    transaction_date: datetime

    transaction_text: str = Field(
        min_length=3,
        max_length=2000,
    )

    merchant: str = Field(
        min_length=1,
        max_length=200,
    )

    merchant_group: str = Field(
        min_length=1,
        max_length=200,
    )

    amount: Decimal = Field(
        gt=0,
        max_digits=15,
        decimal_places=2,
        allow_inf_nan=False,
    )

    currency: str = Field(default="INR")

    transaction_type: TransactionType

    payment_mode: PaymentMode

    category: str

    subcategory: str

    template_id: str = Field(
        min_length=1,
        max_length=100,
    )

    source: DataSource

    is_synthetic: bool

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Currency must be a string.")

        value = value.strip().upper()

        aliases = {
            "RS": "INR",
            "RS.": "INR",
            "RUPEES": "INR",
            "\u20b9": "INR",
        }

        value = aliases.get(value, value)

        if value != "INR":
            raise ValueError(
                "Dataset version 2.0 supports INR only."
            )

        return value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if not is_valid_category(value):
            raise ValueError(
                f"Unsupported training category: {value}"
            )

        return value

    @model_validator(mode="after")
    def validate_transaction(self):
        if not is_valid_subcategory(
            self.category,
            self.subcategory,
        ):
            raise ValueError(
                f"Invalid subcategory '{self.subcategory}' "
                f"for category '{self.category}'."
            )

        if not is_valid_direction(
            self.category,
            self.transaction_type.value,
        ):
            raise ValueError(
                f"Invalid transaction direction "
                f"for category '{self.category}'."
            )

        credit_subcategories = {
            "Redemption",
            "Rental Income",
            "Claim Settlement",
        }

        if self.category in {
            "Investment",
            "Rent & Housing",
            "Insurance",
        }:
            expected_direction = (
                TransactionType.CREDIT
                if self.subcategory in credit_subcategories
                else TransactionType.DEBIT
            )

            if self.transaction_type != expected_direction:
                raise ValueError(
                    "Transaction direction does not match "
                    "the subcategory."
                )

        if (
            self.source == DataSource.SYNTHETIC
            and not self.is_synthetic
        ):
            raise ValueError(
                "Synthetic source requires is_synthetic=True."
            )

        if (
            self.source == DataSource.ANONYMIZED_REAL
            and self.is_synthetic
        ):
            raise ValueError(
                "Anonymized real records cannot be synthetic."
            )

        return self

    @property
    def category_id(self) -> int:
        """Return the numerical classification label."""
        return CATEGORY_TO_ID[self.category]

    def to_dataset_row(self) -> dict:
        """Return a CSV-compatible dataset record."""
        row = self.model_dump(mode="json")
        row["category_id"] = self.category_id
        return row

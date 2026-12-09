"""Financial record serialization schemas."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from backend.database.money import paise_to_rupees


class TransactionResponse(BaseModel):

    id: str

    account_id: str

    statement_id: str | None

    source_row: int | None

    transaction_date: date

    transaction_text: str

    merchant: str | None

    amount: float

    amount_paise: int

    currency: str

    transaction_type: str

    category: str

    suggested_category: str | None

    confidence: float | None

    classification_status: str

    review_reasons: list[str]

    prediction_mode: str | None

    model_version: str | None

    created_at: datetime

    @classmethod
    def from_record(cls, record):

        return cls(
            id=record.id,
            account_id=record.account_id,
            statement_id=record.statement_id,
            source_row=record.source_row,
            transaction_date=record.transaction_date,
            transaction_text=record.transaction_text,
            merchant=record.merchant,
            amount=float(
                paise_to_rupees(record.amount_paise)
            ),
            amount_paise=record.amount_paise,
            currency=record.currency,
            transaction_type=record.transaction_type,
            category=record.category,
            suggested_category=record.suggested_category,
            confidence=record.confidence,
            classification_status=record.classification_status,
            review_reasons=record.review_reasons or [],
            prediction_mode=record.prediction_mode,
            model_version=record.model_version,
            created_at=record.created_at,
        )


class TransactionPage(BaseModel):

    total: int

    offset: int

    limit: int

    transactions: list[TransactionResponse]


class StatementResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str

    account_id: str

    filename: str

    file_format: str

    status: str

    total_rows: int

    accepted_rows: int

    rejected_rows: int

    created_at: datetime

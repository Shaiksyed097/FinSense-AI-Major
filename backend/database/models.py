"""FinSense AI relational database models."""

from sqlalchemy import (
    String,
    Text,
    Integer,
    BigInteger,
    Float,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    CheckConstraint,
    Index,
    JSON,
)

from sqlalchemy.orm import mapped_column, relationship

from backend.database.base import (
    Base,
    generate_id,
    utc_now,
)


class User(Base):

    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('USER', 'ADMIN')",
            name="valid_role",
        ),
    )

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    email = mapped_column(
        String(254),
        nullable=False,
        unique=True,
        index=True,
    )

    full_name = mapped_column(
        String(120),
        nullable=False,
    )

    password_hash = mapped_column(
        String(512),
        nullable=False,
    )

    role = mapped_column(
        String(20),
        nullable=False,
        default="USER",
    )

    is_active = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    accounts = relationship(
        "Account",
        back_populates="user",
    )


class Account(Base):

    __tablename__ = "accounts"

    __table_args__ = (

        UniqueConstraint(
            "user_id",
            "name",
            name="uq_account_user_name",
        ),

        CheckConstraint(
            "currency = 'INR'",
            name="supported_currency",
        ),

        CheckConstraint(
            "account_type IN "
            "('SAVINGS', 'CURRENT', 'CREDIT_CARD', 'WALLET', 'OTHER')",
            name="valid_account_type",
        ),
    )

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    user_id = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    name = mapped_column(
        String(120),
        nullable=False,
    )

    account_type = mapped_column(
        String(30),
        nullable=False,
        default="SAVINGS",
    )

    currency = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    is_active = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    user = relationship(
        "User",
        back_populates="accounts",
    )


class Statement(Base):

    __tablename__ = "statements"

    __table_args__ = (

        UniqueConstraint(
            "account_id",
            "file_hash",
            name="uq_statement_account_hash",
        ),

        UniqueConstraint(
            "id",
            "account_id",
            name="uq_statement_id_account",
        ),

        CheckConstraint(
            "file_format IN ('CSV', 'XLSX', 'PDF')",
            name="valid_file_format",
        ),

        CheckConstraint(
            "status IN ('PROCESSING', 'COMPLETED', 'FAILED')",
            name="valid_statement_status",
        ),

        CheckConstraint(
            "total_rows >= 0 AND accepted_rows >= 0 "
            "AND rejected_rows >= 0 "
            "AND accepted_rows + rejected_rows <= total_rows",
            name="valid_row_counts",
        ),
    )

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    account_id = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    filename = mapped_column(
        String(255),
        nullable=False,
    )

    file_hash = mapped_column(
        String(64),
        nullable=False,
    )

    file_format = mapped_column(
        String(10),
        nullable=False,
    )

    status = mapped_column(
        String(20),
        nullable=False,
        default="PROCESSING",
    )

    total_rows = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    accepted_rows = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    rejected_rows = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class Transaction(Base):

    __tablename__ = "transactions"

    __table_args__ = (

        ForeignKeyConstraint(
            ["statement_id", "account_id"],
            ["statements.id", "statements.account_id"],
            ondelete="RESTRICT",
            name="fk_transaction_statement_account",
        ),

        UniqueConstraint(
            "statement_id",
            "source_row",
            name="uq_transaction_statement_row",
        ),

        CheckConstraint(
            "amount_paise > 0",
            name="positive_amount",
        ),

        CheckConstraint(
            "transaction_type IN ('DEBIT', 'CREDIT')",
            name="valid_direction",
        ),

        CheckConstraint(
            "currency = 'INR'",
            name="supported_currency",
        ),

        CheckConstraint(
            "confidence IS NULL OR "
            "(confidence >= 0 AND confidence <= 1)",
            name="valid_confidence",
        ),

        CheckConstraint(
            "classification_status IN "
            "('CLASSIFIED', 'NEEDS_REVIEW', 'MANUALLY_REVIEWED')",
            name="valid_classification_status",
        ),

        CheckConstraint(
            "source_row IS NULL OR source_row > 0",
            name="valid_source_row",
        ),

        Index(
            "ix_transactions_account_date",
            "account_id",
            "transaction_date",
        ),
    )

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    account_id = mapped_column(
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    statement_id = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    source_row = mapped_column(
        Integer,
        nullable=True,
    )

    transaction_date = mapped_column(
        Date,
        nullable=False,
    )

    transaction_text = mapped_column(
        Text,
        nullable=False,
    )

    merchant = mapped_column(
        String(255),
        nullable=True,
    )

    amount_paise = mapped_column(
        BigInteger,
        nullable=False,
    )

    currency = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    transaction_type = mapped_column(
        String(10),
        nullable=False,
    )

    category = mapped_column(
        String(80),
        nullable=False,
        default="Unknown",
        index=True,
    )

    suggested_category = mapped_column(
        String(80),
        nullable=True,
    )

    confidence = mapped_column(
        Float,
        nullable=True,
    )

    classification_status = mapped_column(
        String(30),
        nullable=False,
        default="NEEDS_REVIEW",
    )

    review_reasons = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    prediction_mode = mapped_column(
        String(30),
        nullable=True,
    )

    model_version = mapped_column(
        String(30),
        nullable=True,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class ClassificationReview(Base):

    __tablename__ = "classification_reviews"

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    transaction_id = mapped_column(
        ForeignKey(
            "transactions.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    reviewed_by = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    old_category = mapped_column(
        String(80),
        nullable=False,
    )

    new_category = mapped_column(
        String(80),
        nullable=False,
    )

    reason = mapped_column(
        String(500),
        nullable=True,
    )

    reviewed_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class AuditLog(Base):

    __tablename__ = "audit_logs"

    id = mapped_column(
        String(36),
        primary_key=True,
        default=generate_id,
    )

    user_id = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    action = mapped_column(
        String(80),
        nullable=False,
        index=True,
    )

    entity_type = mapped_column(
        String(50),
        nullable=True,
    )

    entity_id = mapped_column(
        String(36),
        nullable=True,
    )

    details = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        index=True,
    )

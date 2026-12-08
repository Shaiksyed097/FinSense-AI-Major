"""Database integrity and application integration tests."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.database.base import Base
from backend.database.session import build_engine

from backend.database.models import (
    User, Account, Statement, Transaction, AuditLog,
)

from backend.database.money import (
    rupees_to_paise, paise_to_rupees,
)

from backend.database.repositories.accounts import ResourceNotFound

from backend.database.repositories.transactions import (
    get_owned_transaction,
    list_owned_transactions,
)

from backend.api.schemas.accounts import AccountCreate

from backend.api.schemas.transactions import (
    ClassificationReviewRequest,
)

from backend.services.account_service import (
    open_account,
    get_account,
    get_accounts,
    deactivate_account,
    AccountConflict,
)

from backend.services.statement_service import (
    ingest_statement,
    DuplicateStatementError,
)

from backend.services.financial_data_service import (
    load_financial_dataframe,
)

from backend.services.review_service import (
    review_transaction,
    get_review_history,
    ClassificationReviewError,
)

from backend.analytics.financial_summary import financial_summary


@pytest.fixture
def db():

    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    with Session() as session:
        yield session

    engine.dispose()


@pytest.fixture
def owners(db):

    alice = User(
        email="alice@example.com",
        full_name="Alice Test",
        password_hash="test-only-placeholder",
    )

    bob = User(
        email="bob@example.com",
        full_name="Bob Test",
        password_hash="test-only-placeholder",
    )

    db.add_all([alice, bob])
    db.commit()

    account_a = open_account(
        db, alice.id, AccountCreate(name="Savings")
    )

    account_b = open_account(
        db, bob.id, AccountCreate(name="Savings")
    )

    return alice, bob, account_a, account_b


@pytest.fixture
def transaction(db, owners):

    alice, bob, account_a, account_b = owners

    row = Transaction(
        account_id=account_a.id,
        transaction_date=date(2026, 11, 15),
        transaction_text="UPI DMART PURCHASE",
        merchant="DMart",
        amount_paise=125075,
        transaction_type="DEBIT",
        category="Shopping",
        suggested_category="Shopping",
        confidence=0.72,
        classification_status="CLASSIFIED",
        prediction_mode="svm",
    )

    db.add(row)
    db.commit()

    return row


def test_account_isolation(db, owners):

    alice, bob, account_a, account_b = owners

    assert len(get_accounts(db, alice.id)) == 1
    assert len(get_accounts(db, bob.id)) == 1

    with pytest.raises(ResourceNotFound):
        get_account(db, bob.id, account_a.id)


def test_duplicate_account_name(db, owners):

    alice, _, _, _ = owners

    with pytest.raises(AccountConflict):
        open_account(
            db, alice.id, AccountCreate(name="Savings")
        )


def test_account_deactivation(db, owners):

    alice, _, account_a, _ = owners

    result = deactivate_account(
        db, alice.id, account_a.id
    )

    assert not result.is_active
    assert get_accounts(db, alice.id) == []
    assert db.get(Account, account_a.id) is not None


def test_transaction_isolation(db, owners, transaction):

    alice, bob, _, _ = owners

    assert get_owned_transaction(
        db, alice.id, transaction.id
    ).id == transaction.id

    with pytest.raises(ResourceNotFound):
        get_owned_transaction(
            db, bob.id, transaction.id
        )


def test_transaction_pagination(db, owners, transaction):

    alice, _, account_a, _ = owners

    result = list_owned_transactions(
        db, alice.id, account_a.id, limit=1
    )

    assert result["total"] == 1
    assert len(result["transactions"]) == 1


def test_exact_money_conversion():

    assert rupees_to_paise("1250.75") == 125075
    assert rupees_to_paise("0.01") == 1
    assert paise_to_rupees(125075) == Decimal("1250.75")


@pytest.mark.parametrize(
    "amount",
    [0, -1, "NaN", "Infinity", "1.001", True],
)
def test_invalid_money_rejected(amount):

    with pytest.raises(ValueError):
        rupees_to_paise(amount)


def test_database_financial_summary(
    db, owners, transaction
):

    alice, _, account_a, _ = owners

    df = load_financial_dataframe(
        db, alice.id, account_a.id
    )

    result = financial_summary(df)

    assert result["total_debit"] == pytest.approx(1250.75)
    assert result["total_credit"] == 0
    assert result["net_cash_flow"] == pytest.approx(-1250.75)


def test_manual_classification_review(
    db, owners, transaction
):

    alice, _, _, _ = owners

    result = review_transaction(
        db,
        alice.id,
        transaction.id,
        ClassificationReviewRequest(
            category="Groceries",
            reason="Supermarket purchase",
        ),
    )

    assert result["old_category"] == "Shopping"
    assert result["new_category"] == "Groceries"

    assert transaction.category == "Groceries"
    assert transaction.suggested_category == "Shopping"
    assert transaction.confidence == pytest.approx(0.72)

    assert transaction.classification_status == "MANUALLY_REVIEWED"

    history = get_review_history(
        db, alice.id, transaction.id
    )

    assert len(history) == 1
    assert history[0]["new_category"] == "Groceries"


def test_cross_user_review_blocked(
    db, owners, transaction
):

    _, bob, _, _ = owners

    with pytest.raises(ResourceNotFound):
        review_transaction(
            db,
            bob.id,
            transaction.id,
            ClassificationReviewRequest(
                category="Groceries",
                reason="Unauthorized correction",
            ),
        )


def test_invalid_direction_review(
    db, owners, transaction
):

    alice, _, _, _ = owners

    with pytest.raises(ClassificationReviewError):
        review_transaction(
            db,
            alice.id,
            transaction.id,
            ClassificationReviewRequest(
                category="Salary & Income",
                reason="Invalid debit category",
            ),
        )


def test_cross_account_foreign_key(db, owners):

    _, _, account_a, account_b = owners

    statement = Statement(
        account_id=account_a.id,
        filename="sample.csv",
        file_hash="a" * 64,
        file_format="CSV",
        status="COMPLETED",
    )

    db.add(statement)
    db.commit()

    row = Transaction(
        account_id=account_b.id,
        statement_id=statement.id,
        source_row=1,
        transaction_date=date(2026, 11, 15),
        transaction_text="Test transaction",
        amount_paise=10000,
        transaction_type="DEBIT",
    )

    db.add(row)

    with pytest.raises(IntegrityError):
        db.commit()

    db.rollback()


def test_real_statement_import(db, owners):

    alice, bob, account_a, account_b = owners

    samples = sorted(
        Path("data/evaluation/statements").glob("*.csv")
    )

    assert samples, "Sample statement missing"

    sample = samples[0]

    result = ingest_statement(
        db,
        alice.id,
        account_a.id,
        sample.read_bytes(),
        sample.name,
        mode="svm",
    )

    assert result["status"] == "COMPLETED"
    assert result["accepted_rows"] > 0

    assert db.scalar(
        select(func.count(Transaction.id))
    ) == result["accepted_rows"]

    with pytest.raises(DuplicateStatementError):
        ingest_statement(
            db,
            alice.id,
            account_a.id,
            sample.read_bytes(),
            sample.name,
        )

    with pytest.raises(ResourceNotFound):
        ingest_statement(
            db,
            bob.id,
            account_a.id,
            sample.read_bytes(),
            sample.name,
        )

    assert db.scalar(
        select(func.count(Statement.id))
    ) == 1

    assert load_financial_dataframe(
        db, bob.id, account_b.id
    ).empty

    audit = db.scalar(
        select(AuditLog).where(
            AuditLog.action == "STATEMENT_IMPORTED"
        )
    )

    assert audit is not None
    assert audit.user_id == alice.id

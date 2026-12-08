"""Ownership-scoped financial transaction queries."""

from sqlalchemy import select, func

from backend.database.models import Transaction, Account

from backend.database.repositories.accounts import (
    get_owned_account,
    ResourceNotFound,
)


def get_owned_transaction(
    session,
    user_id,
    transaction_id,
):

    statement = (

        select(Transaction)

        .join(
            Account,
            Transaction.account_id == Account.id,
        )

        .where(

            Transaction.id == transaction_id,

            Account.user_id == user_id,

            Account.is_active.is_(True),
        )
    )

    transaction = session.scalar(statement)

    if transaction is None:

        raise ResourceNotFound(
            "Transaction not found"
        )

    return transaction


def list_owned_transactions(
    session,
    user_id,
    account_id,
    offset=0,
    limit=100,
    category=None,
    classification_status=None,
):

    if offset < 0 or not 1 <= limit <= 500:

        raise ValueError("Invalid pagination")

    get_owned_account(
        session,
        user_id,
        account_id,
    )

    conditions = [
        Transaction.account_id == account_id
    ]

    if category is not None:

        conditions.append(
            Transaction.category == category
        )

    if classification_status is not None:

        conditions.append(
            Transaction.classification_status
            == classification_status
        )

    total = session.scalar(

        select(func.count(Transaction.id)).where(
            *conditions
        )
    )

    statement = (

        select(Transaction)

        .where(*conditions)

        .order_by(

            Transaction.transaction_date.desc(),

            Transaction.id,
        )

        .offset(offset)

        .limit(limit)
    )

    return {

        "total": total,

        "offset": offset,

        "limit": limit,

        "transactions": list(
            session.scalars(statement).all()
        ),
    }

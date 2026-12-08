"""Database adapter for financial intelligence engines."""

import pandas as pd

from sqlalchemy import select

from backend.database.models import Transaction

from backend.database.money import paise_to_rupees

from backend.database.repositories.accounts import (
    get_owned_account,
)


FINANCIAL_COLUMNS = [

    "transaction_id",

    "account_id",

    "transaction_date",

    "merchant",

    "category",

    "amount",

    "currency",

    "transaction_type",

    "classification_status",
]


def load_financial_dataframe(
    session,
    user_id,
    account_id,
    start_date=None,
    end_date=None,
):

    get_owned_account(
        session,
        user_id,
        account_id,
    )

    statement = select(Transaction).where(

        Transaction.account_id == account_id
    )

    if start_date is not None:

        statement = statement.where(
            Transaction.transaction_date >= start_date
        )

    if end_date is not None:

        statement = statement.where(
            Transaction.transaction_date <= end_date
        )

    statement = statement.order_by(

        Transaction.transaction_date,

        Transaction.id,
    )

    rows = session.scalars(statement).all()

    records = [

        {

            "transaction_id": row.id,

            "account_id": row.account_id,

            "transaction_date": row.transaction_date,

            "merchant": row.merchant,

            "category": row.category,

            "amount": float(
                paise_to_rupees(row.amount_paise)
            ),

            "currency": row.currency,

            "transaction_type": row.transaction_type,

            "classification_status": row.classification_status,
        }

        for row in rows
    ]

    return pd.DataFrame(
        records,
        columns=FINANCIAL_COLUMNS,
    )

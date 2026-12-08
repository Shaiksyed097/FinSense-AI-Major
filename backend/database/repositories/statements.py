"""Statement persistence and duplicate lookup."""

from sqlalchemy import select

from backend.database.models import Statement

from backend.database.repositories.accounts import (
    get_owned_account,
)


def find_statement_by_hash(
    session,
    account_id,
    file_hash,
):

    return session.scalar(

        select(Statement).where(

            Statement.account_id == account_id,

            Statement.file_hash == file_hash,
        )
    )


def list_owned_statements(
    session,
    user_id,
    account_id,
):

    get_owned_account(
        session,
        user_id,
        account_id,
    )

    statement = select(Statement).where(

        Statement.account_id == account_id

    ).order_by(
        Statement.created_at.desc()
    )

    return list(
        session.scalars(statement).all()
    )

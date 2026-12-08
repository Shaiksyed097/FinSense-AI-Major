"""User-scoped financial account repository."""

from sqlalchemy import select

from backend.database.models import Account


class ResourceNotFound(Exception):

    pass


def get_owned_account(
    session,
    user_id,
    account_id,
    active_only=True,
):

    statement = select(Account).where(

        Account.id == account_id,

        Account.user_id == user_id,
    )

    if active_only:

        statement = statement.where(
            Account.is_active.is_(True)
        )

    account = session.scalar(statement)

    if account is None:

        raise ResourceNotFound(
            "Financial account not found"
        )

    return account


def list_owned_accounts(
    session,
    user_id,
    active_only=True,
):

    statement = select(Account).where(
        Account.user_id == user_id
    )

    if active_only:

        statement = statement.where(
            Account.is_active.is_(True)
        )

    statement = statement.order_by(
        Account.created_at.desc()
    )

    return list(
        session.scalars(statement).all()
    )


def create_account(
    session,
    user_id,
    request,
):

    account = Account(

        user_id=user_id,

        name=request.name,

        account_type=request.account_type,

        currency=request.currency,

        is_active=True,
    )

    session.add(account)

    session.flush()

    return account

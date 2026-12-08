"""Financial account management services."""

from sqlalchemy.exc import IntegrityError

from backend.api.schemas.accounts import AccountResponse

from backend.database.repositories.accounts import (
    create_account,
    get_owned_account,
    list_owned_accounts,
)

from backend.database.repositories.audit import record_audit


class AccountConflict(Exception):

    pass


def open_account(session, user_id, request):

    try:

        account = create_account(
            session,
            user_id,
            request,
        )

        record_audit(

            session,

            action="ACCOUNT_CREATED",

            user_id=user_id,

            entity_type="ACCOUNT",

            entity_id=account.id,
        )

        session.commit()

    except IntegrityError:

        session.rollback()

        raise AccountConflict(
            "Unable to create account or name already exists"
        ) from None

    return AccountResponse.model_validate(account)


def get_accounts(session, user_id):

    return [

        AccountResponse.model_validate(account)

        for account in list_owned_accounts(
            session,
            user_id,
        )
    ]


def get_account(session, user_id, account_id):

    account = get_owned_account(
        session,
        user_id,
        account_id,
    )

    return AccountResponse.model_validate(account)


def deactivate_account(session, user_id, account_id):

    account = get_owned_account(
        session,
        user_id,
        account_id,
    )

    try:

        account.is_active = False

        record_audit(

            session,

            action="ACCOUNT_DEACTIVATED",

            user_id=user_id,

            entity_type="ACCOUNT",

            entity_id=account.id,
        )

        session.commit()

    except Exception:

        session.rollback()

        raise

    return AccountResponse.model_validate(account)

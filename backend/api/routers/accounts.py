"""Financial account REST endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from sqlalchemy.orm import Session

from backend.database.session import get_db

from backend.database.models import User

from backend.api.dependencies.auth import get_current_user

from backend.api.schemas.accounts import (
    AccountCreate,
    AccountResponse,
)

from backend.services.account_service import (
    open_account,
    get_accounts,
    get_account,
    deactivate_account,
)


router = APIRouter(
    prefix="/accounts",
    tags=["Financial Accounts"],
)


@router.post(
    "",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED,
)
def create(
    request: AccountCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return open_account(
        db,
        user.id,
        request,
    )


@router.get(
    "",
    response_model=list[AccountResponse],
)
def list_accounts(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_accounts(
        db,
        user.id,
    )


@router.get(
    "/{account_id}",
    response_model=AccountResponse,
)
def retrieve_account(
    account_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_account(
        db,
        user.id,
        str(account_id),
    )


@router.patch(
    "/{account_id}/deactivate",
    response_model=AccountResponse,
)
def deactivate(
    account_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return deactivate_account(
        db,
        user.id,
        str(account_id),
    )

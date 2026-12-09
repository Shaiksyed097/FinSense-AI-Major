"""Transaction retrieval and manual classification review."""

from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    HTTPException,
)

from sqlalchemy.orm import Session

from backend.database.session import get_db

from backend.database.models import User

from backend.api.dependencies.auth import get_current_user

from backend.config.categories import CATEGORY_NAMES

from backend.api.schemas.transactions import (
    ClassificationReviewRequest,
)

from backend.api.schemas.financial_records import (
    TransactionResponse,
    TransactionPage,
)

from backend.database.repositories.transactions import (
    get_owned_transaction,
    list_owned_transactions,
)

from backend.services.review_service import (
    review_transaction,
    get_review_history,
)


router = APIRouter(
    tags=["Transactions and Reviews"],
)


@router.get(
    "/accounts/{account_id}/transactions",
    response_model=TransactionPage,
)
def transactions(
    account_id: UUID,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    category: str | None = None,
    classification_status: Literal[
        "CLASSIFIED",
        "NEEDS_REVIEW",
        "MANUALLY_REVIEWED",
    ] | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    if (
        category is not None
        and category not in CATEGORY_NAMES
        and category != "Unknown"
    ):

        raise HTTPException(
            status_code=422,
            detail="Unsupported category filter",
        )

    result = list_owned_transactions(
        db,
        user.id,
        str(account_id),
        offset=offset,
        limit=limit,
        category=category,
        classification_status=classification_status,
    )

    return TransactionPage(
        total=result["total"],
        offset=result["offset"],
        limit=result["limit"],
        transactions=[
            TransactionResponse.from_record(record)
            for record in result["transactions"]
        ],
    )


@router.get(
    "/transactions/{transaction_id}",
    response_model=TransactionResponse,
)
def retrieve_transaction(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    record = get_owned_transaction(
        db,
        user.id,
        str(transaction_id),
    )

    return TransactionResponse.from_record(record)


@router.patch("/transactions/{transaction_id}/review")
def review(
    transaction_id: UUID,
    request: ClassificationReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return review_transaction(
        db,
        user.id,
        str(transaction_id),
        request,
    )


@router.get("/transactions/{transaction_id}/reviews")
def review_history(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_review_history(
        db,
        user.id,
        str(transaction_id),
    )

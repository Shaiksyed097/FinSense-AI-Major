"""Grounded financial assistant and personal usage endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.database.models import User

from backend.api.dependencies.auth import (
    get_current_user,
)

from backend.api.schemas.assistant import (
    AssistantRequest,
)

from backend.services.financial_data_service import (
    load_financial_dataframe,
)

from backend.genai.service import analyze_finances

from backend.genai.usage_store import UsageStore

from backend.genai.budget_manager import BudgetManager


router = APIRouter(
    tags=["Generative AI Assistant"],
)


@router.post("/accounts/{account_id}/assistant")
def assistant(
    account_id: UUID,
    request: AssistantRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    user_id = user.id

    df = load_financial_dataframe(
        db,
        user_id,
        str(account_id),
    )

    # Release the read transaction before external inference.
    db.rollback()

    return analyze_finances(
        user_id=user_id,
        question=request.question,
        transactions=df,
        allow_external=request.allow_external,
    )


@router.get("/assistant/usage")
def personal_usage(
    user: User = Depends(get_current_user),
):

    store = UsageStore()

    budget = BudgetManager.from_environment(
        store.db_path
    )

    return {
        "usage": store.daily_summary(
            user_id=user.id
        ),
        "budget": budget.summary(
            user_id=user.id
        ),
    }

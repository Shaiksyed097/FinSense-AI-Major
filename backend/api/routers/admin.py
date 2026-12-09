"""Administrator-only GenAI monitoring endpoints."""

from fastapi import APIRouter, Depends

from backend.database.models import User

from backend.api.dependencies.auth import (
    get_current_admin,
)

from backend.genai.usage_store import UsageStore

from backend.genai.budget_manager import BudgetManager


router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)


@router.get("/usage")
def global_usage(
    admin: User = Depends(get_current_admin),
):

    store = UsageStore()

    return {
        "scope": "GLOBAL",
        "usage": store.daily_summary(),
    }


@router.get("/budget")
def global_budget(
    admin: User = Depends(get_current_admin),
):

    store = UsageStore()

    budget = BudgetManager.from_environment(
        store.db_path
    )

    return {
        "scope": "GLOBAL",
        "budget": budget.summary(),
    }

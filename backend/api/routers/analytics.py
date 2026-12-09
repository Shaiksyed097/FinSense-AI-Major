"""Financial intelligence REST endpoints."""

from datetime import date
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

from backend.api.dependencies.auth import (
    get_current_user,
)

from backend.services.intelligence_service import (
    get_financial_summary,
    get_anomaly_analysis,
    get_recurring_analysis,
    get_expense_forecast,
)


router = APIRouter(
    prefix="/accounts",
    tags=["Financial Intelligence"],
)


@router.get("/{account_id}/analytics/summary")
def summary(
    account_id: UUID,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    if (
        start_date is not None
        and end_date is not None
        and start_date > end_date
    ):

        raise HTTPException(
            status_code=422,
            detail="Start date must precede end date",
        )

    return get_financial_summary(
        db,
        user.id,
        str(account_id),
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/{account_id}/analytics/anomalies")
def anomalies(
    account_id: UUID,
    recent_months: int = Query(3, ge=1, le=6),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_anomaly_analysis(
        db,
        user.id,
        str(account_id),
        recent_months=recent_months,
    )


@router.get("/{account_id}/analytics/recurring")
def recurring(
    account_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_recurring_analysis(
        db,
        user.id,
        str(account_id),
    )


@router.get("/{account_id}/analytics/forecast")
def forecast(
    account_id: UUID,
    horizon: int = Query(3, ge=1, le=12),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    return get_expense_forecast(
        db,
        user.id,
        str(account_id),
        horizon=horizon,
    )

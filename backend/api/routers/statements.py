"""Bank statement ingestion and retrieval endpoints."""

from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)

from sqlalchemy.orm import Session

from backend.database.session import get_db

from backend.database.models import User

from backend.api.dependencies.auth import get_current_user

from backend.api.schemas.financial_records import StatementResponse

from backend.database.repositories.accounts import get_owned_account

from backend.database.repositories.statements import list_owned_statements

from backend.services.statement_service import ingest_statement


router = APIRouter(
    prefix="/accounts",
    tags=["Bank Statements"],
)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.post(
    "/{account_id}/statements",
    status_code=status.HTTP_201_CREATED,
)
def upload_statement(
    account_id: UUID,
    file: UploadFile = File(...),
    mode: Literal[
        "svm",
        "distilbert",
        "hybrid",
    ] = Form("svm"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    try:

        get_owned_account(
            db,
            user.id,
            str(account_id),
        )

        content = file.file.read(
            MAX_UPLOAD_BYTES + 1
        )

        if len(content) > MAX_UPLOAD_BYTES:

            raise HTTPException(
                status_code=413,
                detail="Statement exceeds 10 MB upload limit",
            )

        if not content:

            raise HTTPException(
                status_code=422,
                detail="Empty statement file",
            )

        try:

            return ingest_statement(
                db,
                user.id,
                str(account_id),
                content,
                file.filename or "",
                mode=mode,
            )

        except ValueError:

            raise HTTPException(
                status_code=422,
                detail="Invalid statement format or content",
            ) from None

    finally:

        file.file.close()


@router.get(
    "/{account_id}/statements",
    response_model=list[StatementResponse],
)
def statements(
    account_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):

    records = list_owned_statements(
        db,
        user.id,
        str(account_id),
    )

    return [
        StatementResponse.model_validate(record)
        for record in records
    ]

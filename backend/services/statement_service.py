"""Statement ingestion and atomic transaction persistence."""

import hashlib

from datetime import date
from pathlib import PurePosixPath

from sqlalchemy.exc import IntegrityError

from backend.database.models import Statement, Transaction

from backend.database.money import rupees_to_paise

from backend.database.repositories.accounts import (
    get_owned_account,
)

from backend.database.repositories.statements import (
    find_statement_by_hash,
)

from backend.database.repositories.audit import record_audit

from backend.document_processing.pipeline import (
    process_statement,
)


class DuplicateStatementError(Exception):

    pass


class StatementProcessingError(Exception):

    pass


def ingest_statement(
    session,
    user_id,
    account_id,
    content,
    filename,
    mode="svm",
):

    get_owned_account(
        session,
        user_id,
        account_id,
    )

    if mode not in ("svm", "distilbert", "hybrid"):

        raise ValueError("Unsupported classification mode")

    if not isinstance(content, bytes) or not content:

        raise ValueError("Empty or invalid statement")

    if len(content) > 10 * 1024 * 1024:

        raise ValueError("Statement exceeds upload limit")

    safe_filename = PurePosixPath(
        filename.replace("\\", "/")
    ).name

    if not safe_filename or len(safe_filename) > 255:

        raise ValueError("Invalid filename")

    file_format = PurePosixPath(
        safe_filename
    ).suffix.lstrip(".").upper()

    if file_format not in ("CSV", "XLSX", "PDF"):

        raise ValueError("Unsupported statement format")

    file_hash = hashlib.sha256(content).hexdigest()

    existing = find_statement_by_hash(

        session,

        account_id,

        file_hash,
    )

    if existing is not None:

        raise DuplicateStatementError(
            "This statement has already been uploaded"
        )

    # Perform expensive classification outside the
    # database write transaction.

    session.rollback()

    result = process_statement(

        content,

        safe_filename,

        account_id,

        mode=mode,
    )

    if result["status"] != "PROCESSED":

        raise StatementProcessingError(
            "Statement contains no valid transactions"
        )

    rows = result["transactions"]

    rejected = result.get("rejected_rows", [])

    if not rows:

        raise StatementProcessingError(
            "No valid transactions available"
        )

    try:

        get_owned_account(

            session,

            user_id,

            account_id,
        )

        statement = Statement(

            account_id=account_id,

            filename=safe_filename,

            file_hash=file_hash,

            file_format=file_format,

            status="COMPLETED",

            total_rows=len(rows) + len(rejected),

            accepted_rows=len(rows),

            rejected_rows=len(rejected),
        )

        session.add(statement)

        session.flush()

        for row in rows:

            transaction = Transaction(

                id=row["transaction_id"],

                account_id=account_id,

                statement_id=statement.id,

                source_row=row["source_row"],

                transaction_date=date.fromisoformat(
                    str(row["transaction_date"])[:10]
                ),

                transaction_text=row["transaction_text"],

                merchant=row.get("merchant"),

                amount_paise=rupees_to_paise(
                    row["amount"]
                ),

                currency="INR",

                transaction_type=row["transaction_type"],

                category=row["category"],

                suggested_category=row.get(
                    "suggested_category"
                ),

                confidence=row.get("confidence"),

                classification_status=row[
                    "classification_status"
                ],

                review_reasons=row.get(
                    "review_reasons", []
                ),

                prediction_mode=mode,

                model_version="2.0.0",
            )

            session.add(transaction)

        record_audit(

            session,

            action="STATEMENT_IMPORTED",

            user_id=user_id,

            entity_type="STATEMENT",

            entity_id=statement.id,

            details={

                "accepted_rows": len(rows),

                "rejected_rows": len(rejected),

                "prediction_mode": mode,
            },
        )

        session.commit()

    except IntegrityError:

        session.rollback()

        if find_statement_by_hash(
            session,
            account_id,
            file_hash,
        ) is not None:

            raise DuplicateStatementError(
                "This statement has already been uploaded"
            ) from None

        raise StatementProcessingError(
            "Statement persistence failed"
        ) from None

    except Exception:

        session.rollback()

        raise

    return {

        "status": "COMPLETED",

        "statement_id": statement.id,

        "account_id": account_id,

        "filename": safe_filename,

        "total_rows": statement.total_rows,

        "accepted_rows": statement.accepted_rows,

        "rejected_rows": statement.rejected_rows,

        "classified_rows": sum(

            row["classification_status"] == "CLASSIFIED"

            for row in rows
        ),

        "review_required_rows": sum(

            row["classification_status"] == "NEEDS_REVIEW"

            for row in rows
        ),
    }

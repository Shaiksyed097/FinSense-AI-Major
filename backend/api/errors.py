"""Centralized API exception handling."""

import logging

from fastapi import Request

from fastapi.exceptions import RequestValidationError

from fastapi.responses import JSONResponse

from starlette.exceptions import HTTPException

from backend.auth.tokens import AuthenticationError

from backend.services.auth_service import RegistrationError

from backend.services.account_service import AccountConflict

from backend.database.repositories.accounts import ResourceNotFound

from backend.services.statement_service import (
    DuplicateStatementError,
    StatementProcessingError,
)

from backend.services.review_service import (
    ClassificationReviewError,
)


logger = logging.getLogger("finsense.api")


def error_response(
    request,
    status_code,
    code,
    message,
    headers=None,
):

    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={
            "status": "ERROR",
            "error": {
                "code": code,
                "message": message,
            },
            "request_id": getattr(
                request.state,
                "request_id",
                None,
            ),
        },
    )


def register_exception_handlers(app):

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc):

        return error_response(
            request,
            exc.status_code,
            f"HTTP_{exc.status_code}",
            exc.detail if isinstance(exc.detail, str)
            else "Request failed",
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc):

        return error_response(
            request,
            422,
            "VALIDATION_ERROR",
            "Invalid request fields or values",
        )

    @app.exception_handler(AuthenticationError)
    async def authentication_error(request: Request, exc):

        return error_response(
            request,
            401,
            "AUTHENTICATION_FAILED",
            "Invalid email, password or access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(RegistrationError)
    async def registration_error(request: Request, exc):

        return error_response(
            request,
            400,
            "REGISTRATION_FAILED",
            "Registration unavailable",
        )

    @app.exception_handler(ResourceNotFound)
    async def not_found(request: Request, exc):

        return error_response(
            request,
            404,
            "RESOURCE_NOT_FOUND",
            "Requested resource not found",
        )

    @app.exception_handler(AccountConflict)
    async def account_conflict(request: Request, exc):

        return error_response(
            request,
            409,
            "ACCOUNT_CONFLICT",
            "Account could not be created",
        )

    @app.exception_handler(DuplicateStatementError)
    async def duplicate_statement(request: Request, exc):

        return error_response(
            request,
            409,
            "DUPLICATE_STATEMENT",
            "This statement has already been uploaded",
        )

    @app.exception_handler(StatementProcessingError)
    async def statement_error(request: Request, exc):

        return error_response(
            request,
            422,
            "STATEMENT_PROCESSING_FAILED",
            "Unable to process statement",
        )

    @app.exception_handler(ClassificationReviewError)
    async def review_error(request: Request, exc):

        return error_response(
            request,
            422,
            "INVALID_CLASSIFICATION_REVIEW",
            "Category conflicts with transaction direction",
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc):

        logger.error(
            "Unexpected API failure: type=%s request_id=%s",
            type(exc).__name__,
            getattr(request.state, "request_id", None),
        )

        return error_response(
            request,
            500,
            "INTERNAL_SERVER_ERROR",
            "An unexpected server error occurred",
        )

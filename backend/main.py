"""FinSense AI 2.0 REST API entry point."""

from fastapi import FastAPI

from backend.auth.config import get_auth_settings

from backend.api.errors import register_exception_handlers

from backend.api.middleware import RequestTrackingMiddleware

from backend.api.routers import (
    auth,
    accounts,
    system,
)


def create_app():

    # Validate authentication configuration at startup.
    get_auth_settings()

    app = FastAPI(
        title="FinSense AI 2.0",
        version="2.0.0",
        description=(
            "An intelligent NLP and Generative AI framework "
            "for financial transaction classification, "
            "anomaly detection and personal finance analytics."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        debug=False,
    )

    app.add_middleware(RequestTrackingMiddleware)

    register_exception_handlers(app)

    app.include_router(
        system.router,
        prefix="/api/v1",
    )

    app.include_router(
        auth.router,
        prefix="/api/v1",
    )

    app.include_router(
        accounts.router,
        prefix="/api/v1",
    )


    from backend.api.routers import (
        nlp,
        statements,
        transactions,
    )

    from backend.api.routers import spelling

    app.include_router(
        nlp.router,
        prefix="/api/v1",
    )

    app.include_router(
        statements.router,
        prefix="/api/v1",
    )

    app.include_router(
        transactions.router,
        prefix="/api/v1",
    )


    from backend.api.routers import (
        analytics,
        assistant,
        admin,
    )

    app.include_router(
        analytics.router,
        prefix="/api/v1",
    )

    app.include_router(
        assistant.router,
        prefix="/api/v1",
    )

    app.include_router(
        admin.router,
        prefix="/api/v1",
    )

    @app.get("/", tags=["System"])
    def root():

        return {
            "service": "FinSense AI 2.0",
            "version": "2.0.0",
            "status": "RUNNING",
            "documentation": "/docs",
            "health": "/api/v1/health",
        }

    return app


app = create_app()

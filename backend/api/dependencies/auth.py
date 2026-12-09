"""FastAPI authentication and authorization dependencies."""

from fastapi import Depends, HTTPException, status

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from sqlalchemy.orm import Session

from backend.database.session import get_db

from backend.database.models import User

from backend.auth.tokens import AuthenticationError

from backend.services.auth_service import (
    resolve_authenticated_user,
    require_admin,
)


bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="JWT Authentication",
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:

    if credentials is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:

        return resolve_authenticated_user(
            db,
            credentials.credentials,
        )

    except AuthenticationError:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


def get_current_admin(
    user: User = Depends(get_current_user),
) -> User:

    try:

        return require_admin(user)

    except PermissionError:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        ) from None

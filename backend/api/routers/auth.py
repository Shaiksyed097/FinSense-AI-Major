"""Authentication REST endpoints."""

from fastapi import APIRouter, Depends, status

from sqlalchemy.orm import Session

from backend.auth.rate_limiter import (
    limit_login,
    limit_registration,
)

from backend.database.session import get_db

from backend.database.models import User

from backend.api.dependencies.auth import get_current_user

from backend.api.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse,
)

from backend.services.auth_service import (
    register_user,
    authenticate_user,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_registration)],
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):

    return register_user(db, request)


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(limit_login)],
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):

    return authenticate_user(db, request)


@router.get(
    "/me",
    response_model=UserResponse,
)
def current_user(
    user: User = Depends(get_current_user),
):

    return UserResponse.model_validate(user)

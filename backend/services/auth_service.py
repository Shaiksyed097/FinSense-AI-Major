"""Registration, authentication and user identity services."""

from sqlalchemy.exc import IntegrityError

from backend.auth.config import get_auth_settings

from backend.auth.passwords import (
    hash_password,
    verify_password,
    DUMMY_PASSWORD_HASH,
)

from backend.auth.tokens import (
    AuthenticationError,
    create_access_token,
    decode_access_token,
)

from backend.database.repositories.users import (
    create_user,
    get_user_by_email,
    get_user_by_id,
)

from backend.database.repositories.audit import record_audit

from backend.api.schemas.auth import (
    UserResponse,
    TokenResponse,
)


class RegistrationError(Exception):

    pass


def register_user(session, request, settings=None):

    settings = settings or get_auth_settings()

    if not settings.allow_public_registration:

        raise RegistrationError("Registration is disabled")

    if get_user_by_email(session, request.email):

        raise RegistrationError("Registration unavailable")

    encoded_password = hash_password(
        request.password.get_secret_value()
    )

    try:

        user = create_user(

            session,

            request.email,

            request.full_name,

            encoded_password,
        )

        record_audit(

            session,

            action="USER_REGISTERED",

            user_id=user.id,

            entity_type="USER",

            entity_id=user.id,
        )

        session.commit()

    except IntegrityError:

        session.rollback()

        raise RegistrationError(
            "Registration unavailable"
        ) from None

    return UserResponse.model_validate(user)


def authenticate_user(session, request, settings=None):

    settings = settings or get_auth_settings()

    user = get_user_by_email(
        session,
        request.email,
    )

    encoded_password = (

        user.password_hash

        if user is not None

        else DUMMY_PASSWORD_HASH
    )

    valid_password = verify_password(

        request.password.get_secret_value(),

        encoded_password,
    )

    if (
        user is None
        or not valid_password
        or not user.is_active
    ):

        record_audit(

            session,

            action="LOGIN_FAILED",

            user_id=user.id if user else None,
        )

        session.commit()

        raise AuthenticationError(
            "Invalid email or password"
        )

    token = create_access_token(
        user.id,
        settings=settings,
    )

    record_audit(

        session,

        action="LOGIN_SUCCESS",

        user_id=user.id,
    )

    session.commit()

    return TokenResponse(

        access_token=token,

        expires_in=(
            settings.access_token_expire_minutes * 60
        ),

        user=UserResponse.model_validate(user),
    )


def resolve_authenticated_user(
    session,
    token,
    settings=None,
):

    payload = decode_access_token(
        token,
        settings=settings,
    )

    user = get_user_by_id(
        session,
        payload["sub"],
    )

    if user is None or not user.is_active:

        raise AuthenticationError(
            "Account unavailable"
        )

    return user


def require_admin(user):

    if not user.is_active or user.role != "ADMIN":

        raise PermissionError(
            "Administrator access required"
        )

    return user

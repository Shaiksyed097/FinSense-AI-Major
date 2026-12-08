"""Authentication and JWT security regression tests."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
import pytest

from sqlalchemy.orm import sessionmaker

from backend.database.base import Base
from backend.database.session import build_engine
from backend.database.models import User

from backend.auth.config import AuthSettings

from backend.auth.passwords import (
    hash_password, verify_password,
)

from backend.auth.tokens import (
    create_access_token,
    decode_access_token,
    AuthenticationError,
)

from backend.api.schemas.auth import (
    RegisterRequest, LoginRequest,
)

from backend.services.auth_service import (
    register_user,
    authenticate_user,
    resolve_authenticated_user,
    require_admin,
    RegistrationError,
)


@pytest.fixture
def settings():

    return AuthSettings(
        secret_key="test-only-secret-" * 8,
    )


@pytest.fixture
def db():

    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    Session = sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    with Session() as session:
        yield session

    engine.dispose()


@pytest.fixture
def registration():

    return RegisterRequest(
        email="student@example.com",
        full_name="FinSense Test User",
        password="Secure-Test-Password-2026",
    )


def test_argon2id_hashing():

    password = "Secure-Test-Password-2026"

    encoded = hash_password(password)

    assert encoded.startswith("$argon2id$")
    assert encoded != password
    assert verify_password(password, encoded)
    assert not verify_password("wrong-password", encoded)


def test_password_random_salt():

    password = "Secure-Test-Password-2026"

    assert hash_password(password) != hash_password(password)


def test_short_password_rejected():

    with pytest.raises(ValueError):
        hash_password("short")


def test_jwt_round_trip(settings):

    user_id = str(uuid4())

    token = create_access_token(user_id, settings)

    payload = decode_access_token(token, settings)

    assert payload["sub"] == user_id
    assert payload["token_type"] == "access"
    assert "password" not in payload


def test_jwt_wrong_secret(settings):

    token = create_access_token(
        str(uuid4()), settings
    )

    other = AuthSettings(
        secret_key="different-test-secret-" * 8,
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(token, other)


def test_expired_jwt(settings):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(uuid4()),
        "jti": str(uuid4()),
        "iat": now - timedelta(hours=2),
        "nbf": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
        "iss": settings.issuer,
        "aud": settings.audience,
        "token_type": "access",
    }

    token = jwt.encode(
        payload,
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(AuthenticationError):
        decode_access_token(token, settings)


def test_registration(db, settings, registration):

    user = register_user(
        db, registration, settings
    )

    assert user.role == "USER"
    assert "password_hash" not in user.model_dump()

    stored = db.get(User, user.id)

    assert stored.password_hash.startswith("$argon2id$")


def test_duplicate_registration(
    db, settings, registration
):

    register_user(db, registration, settings)

    with pytest.raises(RegistrationError):
        register_user(db, registration, settings)


def test_login(db, settings, registration):

    registered = register_user(
        db, registration, settings
    )

    result = authenticate_user(
        db,
        LoginRequest(
            email=registration.email,
            password=registration.password,
        ),
        settings,
    )

    user = resolve_authenticated_user(
        db, result.access_token, settings
    )

    assert user.id == registered.id


def test_wrong_password(db, settings, registration):

    register_user(db, registration, settings)

    with pytest.raises(AuthenticationError):
        authenticate_user(
            db,
            LoginRequest(
                email=registration.email,
                password="Incorrect-Password-2026",
            ),
            settings,
        )


def test_inactive_user_token(
    db, settings, registration
):

    registered = register_user(
        db, registration, settings
    )

    token = create_access_token(
        registered.id, settings
    )

    user = db.get(User, registered.id)

    user.is_active = False

    db.commit()

    with pytest.raises(AuthenticationError):
        resolve_authenticated_user(
            db, token, settings
        )


def test_admin_privilege_blocked(
    db, settings, registration
):

    registered = register_user(
        db, registration, settings
    )

    user = db.get(User, registered.id)

    with pytest.raises(PermissionError):
        require_admin(user)


def test_registration_role_injection():

    with pytest.raises(ValueError):
        RegisterRequest(
            email="student@example.com",
            full_name="Test Student",
            password="Secure-Test-Password-2026",
            role="ADMIN",
        )


def test_registration_disabled(
    db, settings, registration
):

    disabled = settings.model_copy(
        update={"allow_public_registration": False}
    )

    with pytest.raises(RegistrationError):
        register_user(db, registration, disabled)

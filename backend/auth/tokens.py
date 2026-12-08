"""JWT access token generation and verification."""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt

from backend.auth.config import get_auth_settings


class AuthenticationError(Exception):

    pass


def create_access_token(user_id, settings=None):

    settings = settings or get_auth_settings()

    user_id = str(UUID(str(user_id)))

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    payload = {

        "sub": user_id,

        "iat": now,

        "nbf": now,

        "exp": expires_at,

        "iss": settings.issuer,

        "aud": settings.audience,

        "jti": str(uuid4()),

        "token_type": "access",
    }

    return jwt.encode(

        payload,

        settings.secret_key.get_secret_value(),

        algorithm=settings.algorithm,
    )


def decode_access_token(token, settings=None):

    settings = settings or get_auth_settings()

    if not isinstance(token, str) or len(token) > 8192:

        raise AuthenticationError("Invalid access token")

    try:

        payload = jwt.decode(

            token,

            settings.secret_key.get_secret_value(),

            algorithms=[settings.algorithm],

            issuer=settings.issuer,

            audience=settings.audience,

            options={

                "require": [

                    "sub",

                    "iat",

                    "nbf",

                    "exp",

                    "iss",

                    "aud",

                    "jti",

                    "token_type",
                ],
            },
        )

        if payload["token_type"] != "access":

            raise AuthenticationError("Invalid token type")

        UUID(payload["sub"])

        UUID(payload["jti"])

        return payload

    except (jwt.InvalidTokenError, ValueError, TypeError):

        raise AuthenticationError(
            "Invalid or expired access token"
        ) from None

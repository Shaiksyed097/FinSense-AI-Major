"""Secure authentication configuration."""

import os

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(
    PROJECT_ROOT / ".env",
    encoding="utf-8-sig",
    override=False,
)


class AuthSettings(BaseModel):

    model_config = ConfigDict(frozen=True)

    secret_key: SecretStr

    algorithm: str = "HS256"

    access_token_expire_minutes: int = Field(
        default=30,
        ge=5,
        le=120,
    )

    issuer: str = "finsense-ai"

    audience: str = "finsense-api"

    allow_public_registration: bool = True

    @field_validator("secret_key")
    @classmethod
    def validate_secret(cls, value):

        if len(value.get_secret_value()) < 64:

            raise ValueError(
                "JWT secret must contain at least 64 characters"
            )

        return value

    @field_validator("algorithm")
    @classmethod
    def validate_algorithm(cls, value):

        if value != "HS256":

            raise ValueError("Unsupported JWT algorithm")

        return value


@lru_cache(maxsize=1)
def get_auth_settings():

    return AuthSettings(

        secret_key=os.getenv("JWT_SECRET_KEY", ""),

        algorithm=os.getenv("JWT_ALGORITHM", "HS256"),

        access_token_expire_minutes=os.getenv(
            "JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
            "30",
        ),

        issuer=os.getenv(
            "JWT_ISSUER",
            "finsense-ai",
        ),

        audience=os.getenv(
            "JWT_AUDIENCE",
            "finsense-api",
        ),

        allow_public_registration=os.getenv(
            "ALLOW_PUBLIC_REGISTRATION",
            "true",
        ),
    )

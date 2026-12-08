"""Authentication request and response schemas."""

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
)

from backend.auth.passwords import validate_password


class RegisterRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    full_name: str = Field(
        min_length=2,
        max_length=120,
    )

    password: SecretStr

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value):

        value = " ".join(value.split())

        if len(value) < 2:

            raise ValueError("Invalid full name")

        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value):

        validate_password(value.get_secret_value())

        return value


class LoginRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    password: SecretStr


class UserResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str

    email: EmailStr

    full_name: str

    role: str

    is_active: bool

    created_at: datetime


class TokenResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    expires_in: int

    user: UserResponse

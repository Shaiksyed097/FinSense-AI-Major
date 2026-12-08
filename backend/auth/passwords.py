"""Argon2id password hashing and verification."""

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError


password_hasher = PasswordHash.recommended()


def validate_password(password):

    if not isinstance(password, str):

        raise TypeError("Password must be a string")

    if not 12 <= len(password) <= 128:

        raise ValueError(
            "Password must contain 12 to 128 characters"
        )

    if len(password.encode("utf-8")) > 512:

        raise ValueError("Password exceeds byte limit")

    if not password.strip():

        raise ValueError("Password cannot be blank")

    return password


def hash_password(password):

    validate_password(password)

    return password_hasher.hash(password)


def verify_password(password, encoded_hash):

    if not isinstance(password, str):

        return False

    if not 1 <= len(password) <= 128:

        return False

    if len(password.encode("utf-8")) > 512:

        return False

    try:

        return password_hasher.verify(
            password,
            encoded_hash,
        )

    except (UnknownHashError, ValueError, TypeError):

        return False


# Used when a login email does not exist, reducing
# timing differences between known and unknown users.

DUMMY_PASSWORD_HASH = password_hasher.hash(
    "FinSense-Dummy-Password-Not-A-Real-Account"
)

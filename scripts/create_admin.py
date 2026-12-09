"""Provision an administrator through a trusted CLI."""

from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.api.schemas.auth import RegisterRequest
from backend.auth.passwords import hash_password

from backend.database.session import session_scope

from backend.database.repositories.users import (
    create_user,
    get_user_by_email,
)

from backend.database.repositories.audit import record_audit


def main():

    print("=" * 55)
    print("FinSense AI 2.0 - Administrator Provisioning")
    print("=" * 55)

    email = input("Administrator email: ").strip()

    full_name = input("Full name: ").strip()

    password = getpass("Password: ")

    confirmation = getpass("Confirm password: ")

    if password != confirmation:

        print("ERROR: Passwords do not match.")

        return 1

    try:

        request = RegisterRequest(
            email=email,
            full_name=full_name,
            password=password,
        )

        encoded_password = hash_password(
            request.password.get_secret_value()
        )

    except (ValidationError, ValueError):

        print(
            "ERROR: Invalid registration details. "
            "Use a valid email, a name of 2-120 characters "
            "and a password of 12-128 characters "
            "within the supported byte limit."
        )

        return 1

    print()
    print("Email:", request.email)
    print("Name:", request.full_name)
    print("Role: ADMIN")

    confirm = input(
        "Type CREATE ADMIN to confirm: "
    ).strip()

    if confirm != "CREATE ADMIN":

        print("Administrator creation cancelled.")

        return 1

    try:

        with session_scope() as session:

            if get_user_by_email(session, request.email):

                print(
                    "ERROR: An account with this email "
                    "already exists. No changes made."
                )

                return 1

            user = create_user(
                session,
                request.email,
                request.full_name,
                encoded_password,
            )

            user.role = "ADMIN"

            session.flush()

            record_audit(
                session,
                action="ADMIN_CREATED",
                user_id=user.id,
                entity_type="USER",
                entity_id=user.id,
                details={
                    "role": "ADMIN",
                    "provisioning_method": "TRUSTED_CLI",
                },
            )

            user_id = user.id

    except IntegrityError:

        print(
            "ERROR: Administrator creation conflicts "
            "with an existing database record."
        )

        return 1

    except SQLAlchemyError:

        print(
            "ERROR: Database operation failed. "
            "Administrator creation was rolled back."
        )

        return 1

    print()
    print("SUCCESS: Administrator account created.")
    print("User ID:", user_id)
    print("Role: ADMIN")

    return 0


if __name__ == "__main__":

    try:

        raise SystemExit(main())

    except (KeyboardInterrupt, EOFError):

        print()
        print("Administrator creation cancelled.")

        raise SystemExit(1)

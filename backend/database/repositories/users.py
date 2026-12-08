"""User persistence and lookup operations."""

from sqlalchemy import select

from backend.database.models import User


def normalize_email(email):

    return str(email).strip().casefold()


def get_user_by_email(session, email):

    statement = select(User).where(

        User.email == normalize_email(email)
    )

    return session.scalar(statement)


def get_user_by_id(session, user_id):

    return session.get(User, user_id)


def create_user(
    session,
    email,
    full_name,
    password_hash,
):

    user = User(

        email=normalize_email(email),

        full_name=full_name,

        password_hash=password_hash,

        role="USER",

        is_active=True,
    )

    session.add(user)

    session.flush()

    return user

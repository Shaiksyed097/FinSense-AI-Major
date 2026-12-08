"""SQLAlchemy engine and transactional session management."""

from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import make_url
from sqlalchemy.pool import StaticPool

from backend.database.config import get_database_url


def build_engine(database_url):

    url = make_url(database_url)

    options = {
        "pool_pre_ping": True,
    }

    if url.get_backend_name() == "sqlite":

        options["connect_args"] = {
            "check_same_thread": False,
            "timeout": 30,
        }

        if url.database in (None, "", ":memory:"):

            options["poolclass"] = StaticPool

    engine = create_engine(url, **options)

    if url.get_backend_name() == "sqlite":

        @event.listens_for(engine, "connect")
        def configure_sqlite(connection, record):

            cursor = connection.cursor()

            try:

                cursor.execute("PRAGMA foreign_keys=ON")

                cursor.execute("PRAGMA busy_timeout=30000")

            finally:

                cursor.close()

    return engine


engine = build_engine(get_database_url())


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_db():

    session = SessionLocal()

    try:

        yield session

    finally:

        session.close()


@contextmanager
def session_scope():

    session = SessionLocal()

    try:

        yield session

        session.commit()

    except Exception:

        session.rollback()

        raise

    finally:

        session.close()

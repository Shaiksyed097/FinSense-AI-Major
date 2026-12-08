"""Database configuration."""

import os

from pathlib import Path
from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(
    PROJECT_ROOT / ".env",
    encoding="utf-8-sig",
    override=False,
)


@lru_cache(maxsize=1)
def get_database_url():

    raw_url = os.getenv(
        "DATABASE_URL",
        "sqlite:///./data/finsense.db",
    )

    url = make_url(raw_url)

    if url.get_backend_name() == "sqlite":

        if url.database and url.database != ":memory:":

            database_path = Path(url.database)

            if not database_path.is_absolute():

                database_path = PROJECT_ROOT / database_path

            database_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            url = url.set(
                database=str(database_path.resolve())
            )

    return url

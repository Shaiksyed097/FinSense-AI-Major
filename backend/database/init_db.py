"""Initialize the local development database."""

from sqlalchemy import inspect

from backend.database.base import Base
from backend.database.session import engine
from backend.database import models


def initialize_database():

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)

    tables = sorted(
        inspector.get_table_names()
    )

    return tables


if __name__ == "__main__":

    tables = initialize_database()

    print("=" * 60)

    print("FINSENSE AI - DATABASE INITIALIZATION")

    print("=" * 60)

    for index, table in enumerate(tables, start=1):

        print(f"{index}. {table}")

    print("\nTotal tables:", len(tables))

    print("DATABASE INITIALIZED SUCCESSFULLY")

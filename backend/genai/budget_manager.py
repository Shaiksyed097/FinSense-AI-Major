"""Atomic daily token budget reservations."""

import sqlite3
import os

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class BudgetExceeded(RuntimeError):
    pass


class BudgetManager:

    def __init__(
        self,
        db_path,
        daily_limit=500000,
        user_limit=100000,
    ):

        self.db_path = Path(db_path)

        self.daily_limit = int(daily_limit)

        self.user_limit = int(user_limit)

        if not 0 < self.user_limit <= self.daily_limit:
            raise ValueError("Invalid budget limits")

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with closing(self.connect()) as connection:

            with connection:

                connection.execute("""
                    CREATE TABLE IF NOT EXISTS
                    genai_token_reservations (
                        reservation_id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        usage_date TEXT NOT NULL,
                        reserved_tokens INTEGER NOT NULL,
                        charged_tokens INTEGER NOT NULL,
                        status TEXT NOT NULL
                    )
                """)

                connection.execute("""
                    CREATE INDEX IF NOT EXISTS
                    idx_token_reservation_date_user
                    ON genai_token_reservations(
                        usage_date, user_id
                    )
                """)

    def connect(self):

        return sqlite3.connect(
            self.db_path,
            timeout=30,
        )

    @classmethod
    def from_environment(cls, db_path):

        return cls(

            db_path=db_path,

            daily_limit=int(os.getenv(
                "GENAI_DAILY_TOKEN_LIMIT",
                "500000",
            )),

            user_limit=int(os.getenv(
                "GENAI_USER_DAILY_TOKEN_LIMIT",
                "100000",
            )),
        )

    def reserve(self, user_id, tokens):

        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("User identifier required")

        if not isinstance(tokens, int) or tokens <= 0:
            raise ValueError("Positive token count required")

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        reservation_id = str(uuid4())

        with closing(self.connect()) as connection:

            with connection:

                connection.execute("BEGIN IMMEDIATE")

                global_usage = connection.execute("""
                    SELECT COALESCE(
                        SUM(charged_tokens), 0
                    )
                    FROM genai_token_reservations
                    WHERE usage_date = ?
                """, (today,)).fetchone()[0]

                user_usage = connection.execute("""
                    SELECT COALESCE(
                        SUM(charged_tokens), 0
                    )
                    FROM genai_token_reservations
                    WHERE usage_date = ?
                    AND user_id = ?
                """, (
                    today,
                    user_id,
                )).fetchone()[0]

                if global_usage + tokens > self.daily_limit:

                    raise BudgetExceeded(
                        "Application daily token budget exceeded"
                    )

                if user_usage + tokens > self.user_limit:

                    raise BudgetExceeded(
                        "User daily token budget exceeded"
                    )

                connection.execute("""
                    INSERT INTO genai_token_reservations
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (

                    reservation_id,

                    user_id,

                    today,

                    tokens,

                    tokens,

                    "RESERVED",
                ))

        return reservation_id

    def settle(self, reservation_id, actual_tokens=None):

        if actual_tokens is not None:

            if (
                not isinstance(actual_tokens, int)
                or actual_tokens < 0
            ):

                raise ValueError("Invalid actual token usage")

        with closing(self.connect()) as connection:

            with connection:

                connection.execute("BEGIN IMMEDIATE")

                row = connection.execute("""
                    SELECT reserved_tokens, status
                    FROM genai_token_reservations
                    WHERE reservation_id = ?
                """, (reservation_id,)).fetchone()

                if row is None:
                    raise ValueError("Unknown reservation")

                reserved, status = row

                if status != "RESERVED":
                    raise ValueError("Reservation already settled")

                charged = (
                    reserved
                    if actual_tokens is None
                    else actual_tokens
                )

                final_status = (

                    "USAGE_UNKNOWN"

                    if actual_tokens is None

                    else "SETTLED"
                )

                connection.execute("""
                    UPDATE genai_token_reservations
                    SET charged_tokens = ?, status = ?
                    WHERE reservation_id = ?
                """, (

                    charged,

                    final_status,

                    reservation_id,
                ))

    def summary(self, user_id=None):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        query = """
            SELECT COALESCE(SUM(charged_tokens), 0)
            FROM genai_token_reservations
            WHERE usage_date = ?
        """

        parameters = [today]

        if user_id is not None:

            query += " AND user_id = ?"

            parameters.append(user_id)

        with closing(self.connect()) as connection:

            used = connection.execute(
                query,
                parameters,
            ).fetchone()[0]

        limit = (
            self.daily_limit
            if user_id is None
            else self.user_limit
        )

        return {

            "date_utc": today,

            "limit": limit,

            "charged_tokens": used,

            "remaining_tokens": max(0, limit - used),
        }

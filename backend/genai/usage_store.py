"""Persistent GenAI usage accounting."""

import sqlite3
from contextlib import contextmanager

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]

DEFAULT_DB = ROOT / "data" / "genai_usage.db"


class UsageStore:

    def __init__(self, db_path=DEFAULT_DB):

        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.initialize()

    @contextmanager
    def connect(self):

        connection = sqlite3.connect(
            self.db_path,
            timeout=30,
        )

        connection.row_factory = sqlite3.Row

        try:

            with connection:
                yield connection

        finally:

            connection.close()

    def initialize(self):

        with self.connect() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS genai_usage (
                    usage_id TEXT PRIMARY KEY,
                    request_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    total_tokens INTEGER,
                    latency_seconds REAL,
                    status TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_genai_usage_user_date
                ON genai_usage(user_id, created_at)
            """)

    def record(self, user_id, request_id, trace):

        if not user_id or not request_id:

            raise ValueError(
                "User and request identifiers required"
            )

        with self.connect() as connection:

            connection.execute("""
                INSERT INTO genai_usage VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (

                str(uuid4()),

                request_id,

                user_id,

                trace["provider"],

                trace["model"],

                datetime.now(
                    timezone.utc
                ).isoformat(),

                trace.get("input_tokens"),

                trace.get("output_tokens"),

                trace.get("total_tokens"),

                trace.get("latency_seconds"),

                trace["status"],
            ))

    def daily_summary(self, user_id=None):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        query = """
            SELECT
                COUNT(*) AS attempts,
                COALESCE(SUM(input_tokens), 0)
                    AS input_tokens,
                COALESCE(SUM(output_tokens), 0)
                    AS output_tokens,
                COALESCE(SUM(total_tokens), 0)
                    AS total_tokens,
                COALESCE(SUM(
                    CASE WHEN status IN ('SUCCESS', 'RESPONSE_RECEIVED')
                    THEN 1 ELSE 0 END
                ), 0) AS successful_attempts,
                COALESCE(SUM(
                    CASE WHEN status IN ('SUCCESS', 'RESPONSE_RECEIVED')
                    THEN 1 ELSE 0 END
                ), 0) AS provider_response_attempts,
                COALESCE(SUM(
                    CASE WHEN status = 'PROVIDER_FAILED'
                    THEN 1 ELSE 0 END
                ), 0) AS failed_provider_attempts,
                COALESCE(SUM(
                    CASE WHEN total_tokens IS NULL
                    THEN 1 ELSE 0 END
                ), 0) AS unknown_usage_attempts
            FROM genai_usage
            WHERE substr(created_at, 1, 10) = ?
        """

        parameters = [today]

        if user_id is not None:

            query += " AND user_id = ?"

            parameters.append(user_id)

        with self.connect() as connection:

            row = connection.execute(
                query,
                parameters,
            ).fetchone()

        return {

            "date_utc": today,

            "user_id": user_id,

            **dict(row),
        }


import json
import logging
from time import perf_counter

import psycopg
from psycopg.rows import dict_row

from config.settings import settings
from database.connection import get_readonly_connection
from agent.sql_guard import (
    validate_sql,
    SQLGuardError,
)


logger = logging.getLogger(__name__)


def execute_sql(sql: str) -> str:
    """
    Execute a read-only PostgreSQL SELECT query.

    Only these views are allowed:
    - clean.issue
    - clean.daily_issue_kpis
    - clean.weekly_issue_kpis
    - clean.issue_kpi_summary

    All actual KPI values must come from this tool.

    Args:
        sql: A single PostgreSQL SELECT query.

    Returns:
        JSON containing column names, rows,
        execution status and truncation information.
    """

    start = perf_counter()

    try:
        validated_sql = validate_sql(sql)

    except SQLGuardError as exc:

        logger.warning("SQL rejected: %s", exc)

        return json.dumps({
            "status": "rejected",
            "error": str(exc),
        })

    try:
        max_rows = settings.sql_max_rows

        if not 1 <= max_rows <= 1000:
            raise ValueError(
                "SQL_MAX_ROWS must be between 1 and 1000."
            )

        # Fetch one extra row to detect truncation.
        bounded_sql = (
            "SELECT * FROM ("
            f"{validated_sql}"
            ") AS agent_result "
            f"LIMIT {max_rows + 1}"
        )

        logger.info("SQL query: %s", validated_sql)

        with get_readonly_connection() as conn:

            with conn.cursor(
                row_factory=dict_row
            ) as cur:

                cur.execute(
                    "SET TRANSACTION READ ONLY"
                )

                cur.execute(bounded_sql)

                rows = cur.fetchall()

                columns = [
                    column.name
                    for column in cur.description
                ]

        truncated = len(rows) > max_rows

        rows = rows[:max_rows]

        elapsed = perf_counter() - start

        logger.info(
            "SQL successful | rows=%s | time=%.3fs",
            len(rows),
            elapsed,
        )

        return json.dumps(
            {
                "status": "success",
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "truncated": truncated,
                "execution_time_seconds": round(
                    elapsed,
                    3,
                ),
                "data_source": "PostgreSQL clean schema",
            },
            default=str,
        )

    except (psycopg.Error, ValueError) as exc:

        logger.error("SQL execution failed: %s", exc)

        return json.dumps({
            "status": "error",
            "error": str(exc),
        })

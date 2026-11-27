
from psycopg.rows import dict_row

from database.connection import get_readonly_connection


def get_summary_kpis() -> dict:
    """Retrieve overall issue KPIs."""

    query = """
        SELECT *
        FROM clean.issue_kpi_summary
    """

    with get_readonly_connection() as conn:

        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute(query)

            result = cur.fetchone()

    return result or {}


def get_daily_kpis() -> list[dict]:
    """Retrieve daily issue activity."""

    query = """
        SELECT *
        FROM clean.daily_issue_kpis
        ORDER BY activity_date
    """

    with get_readonly_connection() as conn:

        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute(query)

            return cur.fetchall()


def get_weekly_kpis() -> list[dict]:
    """Retrieve weekly issue activity."""

    query = """
        SELECT *
        FROM clean.weekly_issue_kpis
        ORDER BY week_start
    """

    with get_readonly_connection() as conn:

        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute(query)

            return cur.fetchall()

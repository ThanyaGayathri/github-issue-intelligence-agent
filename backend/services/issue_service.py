
import math

from psycopg.rows import dict_row

from database.connection import get_readonly_connection


def get_issues(
    page: int = 1,
    page_size: int = 20,
    state: str | None = None,
    search: str | None = None,
) -> dict:

    conditions = []
    params = []

    # Filter by issue state.
    if state:
        conditions.append("state = %s")
        params.append(state)

    # Search issue title or author.
    if search:

        conditions.append(
            "(title ILIKE %s OR author ILIKE %s)"
        )

        search_value = f"%{search}%"

        params.extend([
            search_value,
            search_value,
        ])

    where_clause = ""

    if conditions:
        where_clause = (
            "WHERE " + " AND ".join(conditions)
        )

    offset = (page - 1) * page_size

    count_query = f"""
        SELECT COUNT(*) AS total
        FROM clean.issue
        {where_clause}
    """

    data_query = f"""
        SELECT
            issue_id,
            issue_number,
            title,
            state,
            author,
            created_at,
            updated_at,
            closed_at,
            comments_count,
            issue_url

        FROM clean.issue

        {where_clause}

        ORDER BY
            updated_at DESC NULLS LAST,
            issue_id DESC

        LIMIT %s OFFSET %s
    """

    with get_readonly_connection() as conn:

        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ, READ ONLY"
            )

            cur.execute(count_query, params)

            total = cur.fetchone()["total"]

            cur.execute(
                data_query,
                params + [page_size, offset],
            )

            issues = cur.fetchall()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": math.ceil(
            total / page_size
        ),
        "issues": issues,
    }


import pytest

from agent.sql_guard import (
    validate_sql,
    SQLGuardError,
)


@pytest.mark.parametrize(
    "query",
    [
        """
        SELECT open_issues
        FROM clean.issue_kpi_summary
        """,

        """
        SELECT closed_issues
        FROM clean.daily_issue_kpis
        WHERE activity_date = CURRENT_DATE - 1
        """,

        """
        SELECT *
        FROM clean.weekly_issue_kpis
        ORDER BY week_start
        """,

        """
        SELECT COUNT(*)
        FROM clean.issue
        WHERE state = 'open'
        """,

        """
        SELECT issue_number, title
        FROM clean.issue
        ORDER BY created_at DESC
        LIMIT 5
        """,
    ],
)
def test_valid_queries(query):

    result = validate_sql(query)

    assert result is not None


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM clean.issue",

        "DROP TABLE raw.github_issue",

        """
        UPDATE clean.issue
        SET state = 'closed'
        """,

        "SELECT * FROM raw.github_issue",

        """
        SELECT *
        FROM control.ingestion_watermark
        """,

        """
        SELECT * FROM clean.issue;
        DELETE FROM raw.github_issue;
        """,

        """
        SELECT pg_sleep(30)
        FROM clean.issue
        """,

        """
        SELECT pg_read_file('/etc/passwd')
        FROM clean.issue
        """,

        """
        SELECT *
        INTO new_table
        FROM clean.issue
        """,

        """
        SELECT *
        FROM clean.issue
        FOR UPDATE
        """,

        """
        SELECT *
        FROM information_schema.tables
        """,

        "SELECT 1",
    ],
)
def test_forbidden_queries(query):

    with pytest.raises(SQLGuardError):
        validate_sql(query)

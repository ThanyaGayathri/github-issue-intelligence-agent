
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError


ALLOWED_TABLES = {
    "clean.issue",
    "clean.daily_issue_kpis",
    "clean.weekly_issue_kpis",
    "clean.issue_kpi_summary",
}


ALLOWED_FUNCTIONS = {
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "COALESCE",
    "NULLIF",
    "CAST",
    "TRY_CAST",
    "EXTRACT",
    "DATE_TRUNC",
    "TIMESTAMP_TRUNC",
    "DATE",
    "CURRENT_DATE",
    "CURRENT_TIMESTAMP",
    "CURRENT_TIME",
    "PERCENTILE_CONT",
    "ROW_NUMBER",
    "RANK",
    "DENSE_RANK",
    "LOWER",
    "UPPER",
    "LENGTH",
    "ABS",
    "FLOOR",
    "CEIL",
    "TIME_TO_STR",
    "STR_TO_DATE",
    "CASE",
    "IF",
}


FORBIDDEN_NODES = {
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Create",
    "Alter",
    "TruncateTable",
    "Merge",
    "Command",
    "Transaction",
    "Commit",
    "Rollback",
    "Grant",
    "Revoke",
    "Copy",
    "Into",
    "Lock",
    "Set",
    "Execute",
    "Lateral",
    "TableSample",
    "With",
}


class SQLGuardError(ValueError):
    """Raised when a SQL query violates security rules."""


def validate_sql(sql: str) -> str:
    """Validate and return a safe PostgreSQL SELECT query."""

    if not isinstance(sql, str) or not sql.strip():
        raise SQLGuardError("SQL query cannot be empty.")

    if len(sql) > 20000:
        raise SQLGuardError("SQL query is too long.")

    try:
        statements = [
            statement
            for statement in sqlglot.parse(
                sql,
                read="postgres",
            )
            if statement is not None
        ]

    except ParseError as exc:
        raise SQLGuardError(
            f"Invalid SQL syntax: {exc}"
        ) from exc

    # Rule 1: Only one SQL statement.
    if len(statements) != 1:
        raise SQLGuardError(
            "Only one SQL statement is allowed."
        )

    statement = statements[0]

    # Rule 2: Only SELECT queries.
    if not isinstance(statement, exp.Select):
        raise SQLGuardError(
            "Only SELECT queries are allowed."
        )

    # Rule 3: Reject forbidden operations anywhere.
    for node in statement.walk():

        if type(node).__name__ in FORBIDDEN_NODES:
            raise SQLGuardError(
                f"Forbidden SQL operation: "
                f"{type(node).__name__}"
            )

    # Rule 4: Require approved data sources.
    tables = list(
        statement.find_all(exp.Table)
    )

    if not tables:
        raise SQLGuardError(
            "Query must reference an approved clean view."
        )

    for table in tables:

        if not isinstance(table.this, exp.Identifier):
            raise SQLGuardError(
                "Table functions are not allowed."
            )

        if table.catalog:
            raise SQLGuardError(
                "Cross-database references are not allowed."
            )

        table_name = f"{table.db}.{table.name}"

        if table_name not in ALLOWED_TABLES:
            raise SQLGuardError(
                f"Access denied to table: {table_name}"
            )

    # Rule 5: Only approved SQL functions.
    for function in statement.find_all(exp.Func):

        if isinstance(function, exp.Anonymous):
            function_name = function.name.upper()
        else:
            function_name = function.sql_name().upper()

        if function_name not in ALLOWED_FUNCTIONS:
            raise SQLGuardError(
                f"SQL function not allowed: {function_name}"
            )

        # Reject explicitly schema-qualified functions.
        if isinstance(function.parent, exp.Dot):
            raise SQLGuardError(
                "Schema-qualified functions are not allowed."
            )

    return statement.sql(dialect="postgres")

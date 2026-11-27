
from pathlib import Path

from database.connection import get_connection


QUALITY_SQL_FILE = (
    Path(__file__).resolve().parents[2]
    / "database"
    / "sql"
    / "05_quality_checks.sql"
)


def get_quality_results() -> dict:

    sql = QUALITY_SQL_FILE.read_text(
        encoding="utf-8"
    )

    checks = []

    with get_connection() as conn:

        with conn.cursor() as cur:

            cur.execute(
                "SET TRANSACTION READ ONLY"
            )

            cur.execute(
                sql,
                prepare=False,
            )

            while True:

                if cur.description is not None:

                    for row in cur.fetchall():

                        checks.append({
                            "check_name": row[0],
                            "passed": bool(row[1]),
                            "violation_count": int(row[2]),
                        })

                if not cur.nextset():
                    break

    if len(checks) != 3:
        raise RuntimeError(
            "Expected three quality check results."
        )

    passed_checks = sum(
        check["passed"]
        for check in checks
    )

    failed_checks = len(checks) - passed_checks

    return {
        "status": (
            "passed"
            if failed_checks == 0
            else "failed"
        ),

        "total_checks": len(checks),

        "passed_checks": passed_checks,

        "failed_checks": failed_checks,

        "checks": checks,
    }


def require_quality_pass() -> None:

    result = get_quality_results()

    if result["status"] != "passed":

        raise RuntimeError(
            "Data quality checks failed. "
            "Analytics are temporarily unavailable."
        )

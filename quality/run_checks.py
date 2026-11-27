
from config.settings import BASE_DIR
from database.connection import get_connection


SQL_FILE = (
    BASE_DIR
    / "database"
    / "sql"
    / "05_quality_checks.sql"
)


def run_checks(conn):

    sql = SQL_FILE.read_text(encoding="utf-8")

    results = []

    with conn.cursor() as cur:

        # This trusted SQL file contains three statements.
        cur.execute(sql, prepare=False)

        while True:

            if cur.description is not None:

                for row in cur.fetchall():

                    results.append({
                        "check_name": row[0],
                        "passed": row[1],
                        "violation_count": row[2],
                    })

            if not cur.nextset():
                break

    if len(results) != 3:
        raise RuntimeError(
            "Expected exactly three quality checks"
        )

    return results


def main():

    print("=" * 60)
    print("DATA QUALITY CHECKS")
    print("=" * 60)

    with get_connection() as conn:
        results = run_checks(conn)

    for result in results:

        status = (
            "PASS" if result["passed"] else "FAIL"
        )

        print(
            f"[{status}] "
            f"{result['check_name']} | "
            f"violations={result['violation_count']}"
        )

    failed = [
        result
        for result in results
        if not result["passed"]
    ]

    if failed:
        raise RuntimeError(
            f"{len(failed)} quality checks failed"
        )

    print("All quality checks passed.")

    return results


if __name__ == "__main__":
    main()


from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from database.connection import get_connection
from quality.run_checks import run_checks


def main():

    bad_record = {
        "id": -999999,
        "number": -999999,
        "title": "Intentional quality test record",
        "state": "closed",
        "user": {
            "login": "quality_test"
        },
        "created_at": "2026-11-25T10:00:00Z",
        "updated_at": "2026-11-26T10:00:00Z",
        "closed_at": "2026-11-20T10:00:00Z",
        "comments": 0,
        "html_url": None,
    }

    with get_connection() as conn:

        try:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO raw.github_issue (
                        file_path,
                        line_number,
                        pulled_at,
                        record_key,
                        payload
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        "quality_test/bad_record.ndjson",
                        1,
                        datetime.now(timezone.utc),
                        bad_record["id"],
                        Jsonb(bad_record),
                    ),
                )

            print("Intentional bad record inserted.")

            results = run_checks(conn)

            for result in results:

                status = (
                    "PASS"
                    if result["passed"]
                    else "FAIL"
                )

                print(
                    f"[{status}] "
                    f"{result['check_name']} | "
                    f"violations="
                    f"{result['violation_count']}"
                )

            failed = {
                result["check_name"]
                for result in results
                if not result["passed"]
            }

            if failed != {"valid_closure_timestamp"}:
                raise AssertionError(
                    f"Unexpected quality results: {failed}"
                )

            print(
                "TEST PASSED: "
                "Invalid closure timestamp detected."
            )

        finally:

            conn.rollback()

            print(
                "Transaction rolled back. "
                "Bad record removed."
            )


if __name__ == "__main__":
    main()

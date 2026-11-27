
import time

from database.connection import get_connection
from ingestion.pull_issues import main as pull_issues
from database.raw_loader import main as load_raw
from quality.run_checks import main as quality_checks


def main():

    started_at = time.perf_counter()

    print("=" * 60)
    print("GITHUB ISSUE INTELLIGENCE - DATA PIPELINE")
    print("=" * 60)

    with get_connection() as lock_conn:

        with lock_conn.cursor() as cur:
            cur.execute(
                """
                SELECT pg_try_advisory_lock(
                    hashtextextended(
                        'github_capstone_pipeline', 0
                    )
                )
                """
            )

            acquired = cur.fetchone()[0]

        if not acquired:
            raise RuntimeError(
                "Another pipeline is already running"
            )

        try:

            print("\nSTEP 1: GITHUB TO LANDING")
            file_path = pull_issues()

            print("\nSTEP 2: LANDING TO RAW")
            load_result = load_raw()

            print("\nSTEP 3: DATA QUALITY CHECKS")
            quality_checks()

            elapsed = time.perf_counter() - started_at

            print("\n" + "=" * 60)
            print("PIPELINE COMPLETED SUCCESSFULLY")
            print("=" * 60)

            print("Landing file:", file_path)
            print("Records inserted:", load_result["inserted"])
            print("Duplicates skipped:", load_result["skipped"])
            print(f"Elapsed time: {elapsed:.2f} seconds")

        except Exception as exc:

            print("\nPIPELINE FAILED")
            print("Reason:", str(exc))

            raise

        finally:

            with lock_conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT pg_advisory_unlock(
                        hashtextextended(
                            'github_capstone_pipeline', 0
                        )
                    )
                    """
                )


if __name__ == "__main__":
    main()

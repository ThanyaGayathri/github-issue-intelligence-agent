
from datetime import datetime, timedelta, timezone
from pathlib import Path

from config.settings import settings
from database.connection import get_connection
from ingestion.github_api import fetch_all_issues
from ingestion.landing import write_landing_file
from ingestion.watermark import (
    get_watermark,
    update_watermark,
)

IST = timezone(timedelta(hours=5, minutes=30))


def main() -> Path:

    print("=" * 60)
    print("GITHUB ISSUE INGESTION")
    print("=" * 60)

    # Prevent concurrent pulls for the same repository.
    with get_connection() as lock_conn:

        with lock_conn.cursor() as cur:
            cur.execute(
                """
                SELECT pg_try_advisory_lock(
                    hashtextextended(%s, 0)
                )
                """,
                (settings.source_name,),
            )

            acquired = cur.fetchone()[0]

        if not acquired:
            raise RuntimeError(
                "Another ingestion is already running"
            )

        try:
            # Capture the ingestion boundary.
            pull_started_at = datetime.now(timezone.utc)

            # Calculate today's midnight in IST.
            today_start = (
                pull_started_at.astimezone(IST)
                .replace(
                    hour=0,
                    minute=0,
                    second=0,
                    microsecond=0,
                )
                .astimezone(timezone.utc)
            )

            watermark = get_watermark()

            # Restrict ingestion to today's data.
            if watermark is None:
                effective_watermark = today_start
            else:
                effective_watermark = max(
                    watermark - timedelta(seconds=1),
                    today_start,
                )

            since = effective_watermark.strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )

            print("Repository:", settings.source_name)
            print("Ingestion mode: TODAY_INCREMENTAL")
            print("Previous watermark:", watermark)
            print("Today's start (UTC):", today_start)
            print("Effective since:", since)
            print("Pull started at:", pull_started_at)

            print(
                "Retrieval window (IST):",
                effective_watermark.astimezone(IST),
                "to",
                pull_started_at.astimezone(IST),
            )

            # Step 1: Retrieve data.
            issues = fetch_all_issues(since=since)

            print("Issues retrieved:", len(issues))

            # Step 2: Persist data.
            file_path = write_landing_file(
                issues=issues,
                pulled_at=pull_started_at,
            )

            # Step 3: Advance watermark only after persistence.
            update_watermark(pull_started_at)

            print("Ingestion completed successfully.")

            return file_path

        finally:
            with lock_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT pg_advisory_unlock(
                        hashtextextended(%s, 0)
                    )
                    """,
                    (settings.source_name,),
                )


if __name__ == "__main__":
    main()

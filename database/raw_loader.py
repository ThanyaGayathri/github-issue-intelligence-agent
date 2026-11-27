
import json
from datetime import datetime, timezone
from pathlib import Path

from psycopg.types.json import Jsonb

from config.settings import settings
from database.connection import get_connection


INSERT_QUERY = """
    INSERT INTO raw.github_issue (
        file_path,
        line_number,
        pulled_at,
        record_key,
        payload
    )
    VALUES (%s, %s, %s, %s, %s)

    ON CONFLICT (file_path, line_number)
    DO NOTHING
"""


def extract_pulled_at(file_path: Path) -> datetime:

    timestamp = file_path.stem.removeprefix("issues-")

    return datetime.strptime(
        timestamp,
        "%Y%m%dT%H%M%S%fZ",
    ).replace(tzinfo=timezone.utc)


def load_file(file_path: Path) -> dict:

    relative_path = file_path.relative_to(
        settings.landing_dir
    ).as_posix()

    pulled_at = extract_pulled_at(file_path)

    total_records = 0
    inserted_records = 0

    with get_connection() as conn:

        with conn.cursor() as cur:

            with file_path.open(
                "r",
                encoding="utf-8",
            ) as file:

                for line_number, line in enumerate(
                    file,
                    start=1,
                ):

                    payload = json.loads(line)

                    record_key = payload["id"]

                    cur.execute(
                        INSERT_QUERY,
                        (
                            relative_path,
                            line_number,
                            pulled_at,
                            record_key,
                            Jsonb(payload),
                        ),
                    )

                    total_records += 1
                    inserted_records += cur.rowcount

    skipped_records = (
        total_records - inserted_records
    )

    print("File:", relative_path)
    print("Records read:", total_records)
    print("Records inserted:", inserted_records)
    print("Duplicates skipped:", skipped_records)

    return {
        "read": total_records,
        "inserted": inserted_records,
        "skipped": skipped_records,
    }


def main():

    print("=" * 60)
    print("LANDING TO RAW LOADER")
    print("=" * 60)

    files = sorted(
        settings.landing_dir.rglob("*.ndjson")
    )

    print("Landing files found:", len(files))

    totals = {
        "read": 0,
        "inserted": 0,
        "skipped": 0,
    }

    for file_path in files:

        result = load_file(file_path)

        for key in totals:
            totals[key] += result[key]

        print("-" * 60)

    print("Total records read:", totals["read"])
    print("Total inserted:", totals["inserted"])
    print("Total skipped:", totals["skipped"])

    return totals


if __name__ == "__main__":
    main()

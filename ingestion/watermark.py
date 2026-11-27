
from datetime import datetime, timedelta, timezone

from config.settings import settings
from database.connection import get_connection


def get_watermark() -> datetime:

    query = """
        SELECT last_watermark
        FROM control.ingestion_watermark
        WHERE source_name = %s
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (settings.source_name,))
            row = cur.fetchone()

    if row is not None:
        return row[0]

    return datetime.now(timezone.utc) - timedelta(
        days=settings.initial_lookback_days
    )


def update_watermark(new_watermark: datetime) -> None:

    if new_watermark.tzinfo is None:
        raise ValueError("Watermark must be timezone-aware")

    query = """
        INSERT INTO control.ingestion_watermark (
            source_name,
            last_watermark,
            updated_at
        )
        VALUES (%s, %s, NOW())

        ON CONFLICT (source_name)
        DO UPDATE SET
            last_watermark = EXCLUDED.last_watermark,
            updated_at = NOW()

        WHERE EXCLUDED.last_watermark >
            control.ingestion_watermark.last_watermark
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                query,
                (
                    settings.source_name,
                    new_watermark,
                ),
            )

            updated = cur.rowcount

    if updated:
        print(
            "Watermark advanced:",
            new_watermark.isoformat(),
        )
    else:
        print("Watermark unchanged: newer value exists")


if __name__ == "__main__":
    print("Source:", settings.source_name)
    print("Watermark:", get_watermark().isoformat())

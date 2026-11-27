
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from config.settings import settings


def write_landing_file(
    issues: list[dict],
    pulled_at: datetime,
) -> Path:

    pulled_at = pulled_at.astimezone(timezone.utc)

    date_partition = pulled_at.strftime("%Y-%m-%d")
    timestamp = pulled_at.strftime("%Y%m%dT%H%M%S%fZ")

    landing_dir = (
        settings.landing_dir / f"dt={date_partition}"
    )

    landing_dir.mkdir(parents=True, exist_ok=True)

    file_path = (
        landing_dir / f"issues-{timestamp}.ndjson"
    )

    if file_path.exists():
        raise FileExistsError(
            f"Landing file already exists: {file_path}"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=landing_dir,
            suffix=".tmp",
            delete=False,
        ) as file:

            temp_path = Path(file.name)

            for issue in issues:
                file.write(
                    json.dumps(
                        issue,
                        ensure_ascii=False,
                        allow_nan=False,
                    ) + "\n"
                )

            file.flush()
            os.fsync(file.fileno())

        # Publish completed file without overwriting.
        os.link(temp_path, file_path)

        # Persist the directory entry before advancing watermark.
        dir_fd = os.open(landing_dir, os.O_RDONLY)

        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    print("Landing file:", file_path)
    print("Records written:", len(issues))

    return file_path

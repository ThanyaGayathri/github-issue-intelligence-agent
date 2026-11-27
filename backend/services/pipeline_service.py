
import json
import logging
import subprocess
import sys

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from time import perf_counter


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]

LOG_DIR = BASE_DIR / "logs"

STATUS_FILE = LOG_DIR / "pipeline_status.json"
PIPELINE_LOG = LOG_DIR / "pipeline.log"

_access_lock = RLock()


def utc_now() -> str:

    return datetime.now(
        timezone.utc
    ).isoformat()


def get_pipeline_status() -> dict:

    with _access_lock:

        if not STATUS_FILE.exists():

            return {
                "status": "idle",
                "started_at": None,
                "completed_at": None,
                "elapsed_seconds": None,
                "message": "No backend refresh recorded.",
            }

        return json.loads(
            STATUS_FILE.read_text(
                encoding="utf-8"
            )
        )


def save_status(status: dict) -> None:

    with _access_lock:

        LOG_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        temp_file = STATUS_FILE.with_suffix(".tmp")

        temp_file.write_text(
            json.dumps(status, indent=2),
            encoding="utf-8",
        )

        temp_file.replace(STATUS_FILE)


def reserve_pipeline() -> bool:

    with _access_lock:

        current = get_pipeline_status()

        if current["status"] == "running":
            return False

        save_status({
            "status": "running",
            "started_at": utc_now(),
            "completed_at": None,
            "elapsed_seconds": None,
            "message": "Data refresh started.",
        })

        return True


@contextmanager
def analytics_access():

    # Serialize analytics requests and prevent
    # backend refresh from starting mid-request.
    with _access_lock:

        current = get_pipeline_status()

        if current["status"] in {
            "running",
            "failed",
            "interrupted",
        }:

            raise RuntimeError(
                "Analytics unavailable until a "
                "successful data refresh completes."
            )

        yield


def run_pipeline_job() -> None:

    start = perf_counter()

    status = get_pipeline_status()

    try:

        LOG_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        with PIPELINE_LOG.open(
            "a",
            encoding="utf-8",
        ) as log_file:

            log_file.write(
                f"\nPipeline started: {utc_now()}\n"
            )

            log_file.flush()

            subprocess.run(
                [
                    sys.executable,
                    "-u",
                    "-m",
                    "pipeline.run_pipeline",
                ],
                cwd=BASE_DIR,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                check=True,
            )

        status["status"] = "success"

        status["message"] = (
            "Pipeline completed successfully."
        )

    except Exception:

        logger.exception(
            "Pipeline execution failed."
        )

        status["status"] = "failed"

        status["message"] = (
            "Pipeline failed. Check logs/pipeline.log."
        )

    finally:

        status["completed_at"] = utc_now()

        status["elapsed_seconds"] = round(
            perf_counter() - start,
            3,
        )

        save_status(status)

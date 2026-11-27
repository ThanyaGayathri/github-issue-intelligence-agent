
import json
import logging
import subprocess
import sys
import threading

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from database.connection import get_connection


logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]

RESULT_FILE = (
    BASE_DIR / "evaluation" / "results" / "latest.json"
)

LOG_FILE = BASE_DIR / "logs" / "evaluation.log"

state_lock = threading.Lock()

evaluation_state = {
    "status": "idle",
    "started_at": None,
    "completed_at": None,
    "elapsed_seconds": None,
    "message": None,
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def get_evaluation_results():

    if not RESULT_FILE.exists():

        return {
            "status": "not_evaluated",
            "message": "No evaluation report found.",
        }

    return json.loads(
        RESULT_FILE.read_text(encoding="utf-8")
    )


def get_evaluation_status():

    with state_lock:

        return evaluation_state.copy()


def update_status(**kwargs):

    with state_lock:

        evaluation_state.update(kwargs)


def execute_evaluation():

    start = perf_counter()

    try:

        # Prevent ingestion from changing the dataset
        # while evaluation is running.
        with get_connection() as conn:

            with conn.cursor() as cur:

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
                    "Pipeline is currently running. "
                    "Try evaluation after ingestion completes."
                )

            LOG_FILE.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with LOG_FILE.open(
                "a",
                encoding="utf-8",
            ) as log:

                log.write(
                    f"\nEvaluation started: {utc_now()}\n"
                )

                log.flush()

                subprocess.run(
                    [
                        sys.executable,
                        "-u",
                        "-m",
                        "evaluation.run_evaluation",
                    ],
                    cwd=BASE_DIR,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                    timeout=900,
                )

            report = get_evaluation_results()

            if report.get("status") != "completed":

                raise RuntimeError(
                    "Evaluation did not produce "
                    "a valid completed report."
                )

        update_status(
            status="success",
            message="Evaluation completed successfully.",
        )

    except Exception as exc:

        logger.exception("Evaluation execution failed.")

        update_status(
            status="failed",
            message=(
                str(exc)
                if isinstance(exc, RuntimeError)
                else "Evaluation failed. Check evaluation.log."
            ),
        )

    finally:

        update_status(
            completed_at=utc_now(),
            elapsed_seconds=round(
                perf_counter() - start, 2
            ),
        )


def start_evaluation():

    with state_lock:

        if evaluation_state["status"] == "running":

            return False

        evaluation_state.update({
            "status": "running",
            "started_at": utc_now(),
            "completed_at": None,
            "elapsed_seconds": None,
            "message": "Evaluation is running.",
        })

        worker = threading.Thread(
            target=execute_evaluation,
            daemon=True,
        )

        worker.start()

    return True

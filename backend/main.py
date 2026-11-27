
import logging

from contextlib import asynccontextmanager
from typing import Literal

from backend.services.evaluation_service import (
    get_evaluation_results,
    get_evaluation_status,
    start_evaluation,
)

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    BackgroundTasks,
)

from config.settings import settings

from database.connection import (
    get_readonly_connection,
)

from backend.schemas import (
    ChatRequest,
    ChatResponse,
    IssueResponse,
    QualityResponse,
    PipelineResponse,
)

from backend.services.kpi_service import (
    get_summary_kpis,
    get_daily_kpis,
    get_weekly_kpis,
)

from backend.services.issue_service import (
    get_issues,
)

from backend.services.chat_service import (
    chat_with_agent,
)

from backend.services.quality_service import (
    get_quality_results,
    require_quality_pass,
)

from backend.services.pipeline_service import (
    reserve_pipeline,
    run_pipeline_job,
    get_pipeline_status,
    save_status,
    analytics_access,
    utc_now,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
)

logging.getLogger("httpx").setLevel(
    logging.WARNING
)

logging.getLogger("httpcore").setLevel(
    logging.WARNING
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Recover status after an interrupted backend run.
    status = get_pipeline_status()

    if status["status"] == "running":

        status["status"] = "interrupted"

        status["completed_at"] = utc_now()

        status["message"] = (
            "Previous refresh may have been interrupted. "
            "Check pipeline logs before retrying."
        )

        save_status(status)

    yield


app = FastAPI(
    title="GitHub Issue Intelligence API",

    description=(
        "REST API for GitHub issue analytics, "
        "AI question answering and data ingestion."
    ),

    version="1.0.0",

    lifespan=lifespan,
)


def execute_analytics(function, *args, **kwargs):

    """Apply quality and pipeline gates to analytics."""

    try:

        with analytics_access():

            require_quality_pass()

            return function(
                *args,
                **kwargs,
            )

    except RuntimeError as exc:

        logger.warning(
            "Analytics unavailable: %s",
            exc,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Analytics are temporarily unavailable. "
                "Check pipeline and data quality status."
            ),
        ) from exc

    except Exception as exc:

        logger.exception(
            "Analytics request failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to process the request.",
        ) from exc


# ============================================================
# HEALTH
# ============================================================

@app.get("/")
def root():

    return {
        "application": (
            "GitHub Issue Intelligence API"
        ),
        "version": "1.0.0",
        "documentation": "/docs",
    }


@app.get("/health")
def health():

    try:

        with get_readonly_connection() as conn:

            with conn.cursor() as cur:

                cur.execute("SELECT 1")
                cur.fetchone()

        return {
            "status": "healthy",
            "database": "connected",
            "llm_provider": settings.llm_provider,
        }

    except Exception as exc:

        logger.exception(
            "Database health check failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Database unavailable.",
        ) from exc


# ============================================================
# KPI ENDPOINTS
# ============================================================

@app.get("/kpis/summary")
def summary_kpis():

    return execute_analytics(
        get_summary_kpis
    )


@app.get("/kpis/daily")
def daily_kpis():

    return execute_analytics(
        get_daily_kpis
    )


@app.get("/kpis/weekly")
def weekly_kpis():

    return {
        "coverage_warning": (
            "Historical coverage may be incomplete. "
            "Weekly values describe ingested data only."
        ),

        "data": execute_analytics(
            get_weekly_kpis
        ),
    }


# ============================================================
# ISSUE EXPLORER
# ============================================================

@app.get(
    "/issues",
    response_model=IssueResponse,
)
def issues(

    page: int = Query(
        default=1,
        ge=1,
    ),

    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),

    state: Literal[
        "open",
        "closed",
    ] | None = None,

    search: str | None = Query(
        default=None,
        max_length=200,
    ),
):

    return execute_analytics(
        get_issues,
        page=page,
        page_size=page_size,
        state=state,
        search=search,
    )


# ============================================================
# AI CHAT
# ============================================================

@app.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(request: ChatRequest):

    return execute_analytics(
        chat_with_agent,
        request.question,
    )


# ============================================================
# DATA QUALITY
# ============================================================

@app.get(
    "/quality",
    response_model=QualityResponse,
)
def quality():

    try:

        return get_quality_results()

    except Exception as exc:

        logger.exception(
            "Quality check execution failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve quality results.",
        ) from exc


# ============================================================
# PIPELINE
# ============================================================

@app.post(
    "/pipeline/run",
    response_model=PipelineResponse,
    status_code=202,
)
def trigger_pipeline(
    background_tasks: BackgroundTasks,
):

    if not reserve_pipeline():

        raise HTTPException(
            status_code=409,
            detail="Pipeline is already running.",
        )

    status = get_pipeline_status()

    background_tasks.add_task(
        run_pipeline_job
    )

    return status


@app.get(
    "/pipeline/status",
    response_model=PipelineResponse,
)
def pipeline_status():

    return get_pipeline_status()



@app.get("/evaluation")
def evaluation_results():

    return get_evaluation_results()


@app.get("/evaluation/status")
def evaluation_status():

    return get_evaluation_status()


@app.post("/evaluation/run", status_code=202)
def run_agent_evaluation():

    started = start_evaluation()

    if not started:

        raise HTTPException(
            status_code=409,
            detail="Evaluation is already running.",
        )

    return {
        "status": "running",
        "message": "Evaluation started successfully.",
    }

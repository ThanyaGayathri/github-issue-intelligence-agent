
import requests

from dotenv import dotenv_values
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

env = dotenv_values(BASE_DIR / ".env")

BACKEND_URL = (
    env.get("BACKEND_URL")
    or "http://127.0.0.1:8000"
).rstrip("/")


class APIError(Exception):
    """Raised when a backend request fails."""


def request_api(
    method: str,
    endpoint: str,
    params: dict | None = None,
    payload: dict | None = None,
    timeout: int = 30,
):

    url = f"{BACKEND_URL}{endpoint}"

    try:

        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=payload,
            timeout=timeout,
        )

    except requests.exceptions.ConnectionError as exc:

        raise APIError(
            "Unable to connect to the backend. "
            "Ensure FastAPI is running."
        ) from exc

    except requests.exceptions.Timeout as exc:

        raise APIError(
            "The backend request timed out."
        ) from exc

    except requests.exceptions.RequestException as exc:

        raise APIError(
            "Unable to complete the backend request."
        ) from exc

    if not response.ok:

        try:

            detail = response.json().get(
                "detail",
                "Backend request failed.",
            )

        except ValueError:

            detail = "Backend request failed."

        if not isinstance(detail, str):

            detail = "Invalid request parameters."

        raise APIError(
            f"HTTP {response.status_code}: {detail}"
        )

    try:

        return response.json()

    except ValueError as exc:

        raise APIError(
            "Backend returned an invalid response."
        ) from exc


def get_health():

    return request_api("GET", "/health", timeout=5)


def get_summary():

    return request_api("GET", "/kpis/summary")


def get_daily():

    return request_api("GET", "/kpis/daily")


def get_weekly():

    return request_api("GET", "/kpis/weekly")


def get_issues(
    page=1,
    page_size=20,
    state=None,
    search=None,
):

    params = {
        "page": page,
        "page_size": page_size,
    }

    if state:

        params["state"] = state

    if search:

        params["search"] = search

    return request_api(
        "GET",
        "/issues",
        params=params,
    )


def ask_agent(question: str):

    return request_api(
        "POST",
        "/chat",
        payload={"question": question},
        timeout=120,
    )


def get_quality():

    return request_api("GET", "/quality")


def get_pipeline_status():

    return request_api(
        "GET",
        "/pipeline/status",
    )


def trigger_pipeline():

    return request_api(
        "POST",
        "/pipeline/run",
        timeout=30,
    )
    
def get_evaluation():

    return request_api(
        "GET",
        "/evaluation",
    )


def get_evaluation_status():

    return request_api(
        "GET",
        "/evaluation/status",
    )


def trigger_evaluation():

    return request_api(
        "POST",
        "/evaluation/run",
    )

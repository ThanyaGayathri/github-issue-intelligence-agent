
import json

from unittest.mock import Mock

import pytest
import requests

from config.settings import settings
from ingestion.github_api import fetch_all_issues


SINCE = "2026-09-01T00:00:00Z"


# ============================================================
# TEST HELPERS
# ============================================================

def make_response(data, status_code=200, headers=None):

    response = requests.Response()

    response.status_code = status_code
    response.url = settings.github_api_url
    response._content = json.dumps(data).encode("utf-8")
    response.encoding = "utf-8"

    response.headers.update({
        "Content-Type": "application/json"
    })

    if headers:
        response.headers.update(headers)

    return response


def make_session(responses):

    session = Mock(spec=requests.Session)

    session.get.side_effect = responses

    return session


# ============================================================
# TEST 01 - MULTIPLE PAGE FETCHING
# ============================================================

def test_fetch_multiple_pages():

    next_url = "https://api.github.com/page2"

    page1 = make_response(
        data=[
            {"id": 101, "number": 1, "title": "First issue"},
            {"id": 102, "number": 2, "title": "Second issue"},
        ],
        headers={
            "Link": f'<{next_url}>; rel="next"'
        },
    )

    page2 = make_response(
        data=[
            {"id": 103, "number": 3, "title": "Third issue"}
        ]
    )

    session = make_session([page1, page2])

    result = fetch_all_issues(
        since=SINCE,
        session=session,
    )

    assert len(result) == 3

    assert [item["number"] for item in result] == [1, 2, 3]

    assert session.get.call_count == 2

    first_call = session.get.call_args_list[0]
    second_call = session.get.call_args_list[1]

    assert first_call.args[0] == settings.github_api_url

    assert first_call.kwargs["params"]["since"] == SINCE

    assert second_call.args[0] == next_url

    assert second_call.kwargs["params"] is None


# ============================================================
# TEST 02 - RETRY ON SERVER ERROR
# ============================================================

def test_retry_on_server_error():

    failed = make_response(
        data={"message": "Internal server error"},
        status_code=500,
    )

    successful = make_response(
        data=[
            {"id": 110, "number": 10, "title": "Recovered issue"}
        ]
    )

    session = make_session([failed, successful])

    waits = []

    result = fetch_all_issues(
        since=SINCE,
        session=session,
        sleep_fn=waits.append,
        base_delay=1,
    )

    assert len(result) == 1
    assert result[0]["number"] == 10
    assert session.get.call_count == 2
    assert waits == [1]


# ============================================================
# TEST 03 - RETRY ON RATE LIMIT
# ============================================================

def test_retry_on_429():

    failed = make_response(
        data={"message": "Rate limit exceeded"},
        status_code=429,
        headers={"Retry-After": "2"},
    )

    successful = make_response(
        data=[
            {"id": 120, "number": 20, "title": "Recovered issue"}
        ]
    )

    session = make_session([failed, successful])

    waits = []

    result = fetch_all_issues(
        since=SINCE,
        session=session,
        sleep_fn=waits.append,
        base_delay=1,
    )

    assert len(result) == 1
    assert result[0]["number"] == 20
    assert session.get.call_count == 2
    assert waits == [2]


# ============================================================
# TEST 04 - EXCLUDE PULL REQUESTS
# ============================================================

def test_exclude_pull_requests():

    response = make_response(
        data=[
            {
                "id": 201,
                "number": 1,
                "title": "Actual issue",
            },
            {
                "id": 202,
                "number": 2,
                "title": "Pull request",
                "pull_request": {
                    "url": "https://api.github.com/pulls/2"
                },
            },
            {
                "id": 203,
                "number": 3,
                "title": "Another issue",
            },
        ]
    )

    session = make_session([response])

    result = fetch_all_issues(
        since=SINCE,
        session=session,
    )

    assert len(result) == 2

    assert [item["id"] for item in result] == [201, 203]

    assert all(
        "pull_request" not in item
        for item in result
    )


# ============================================================
# TEST 05 - EMPTY INCREMENTAL RESPONSE
# ============================================================

def test_empty_response():

    session = make_session([
        make_response(data=[])
    ])

    result = fetch_all_issues(
        since=SINCE,
        session=session,
    )

    assert result == []
    assert session.get.call_count == 1


# ============================================================
# TEST 06 - REQUEST PARAMETERS
# ============================================================

def test_request_parameters():

    session = make_session([
        make_response(data=[])
    ])

    fetch_all_issues(
        since=SINCE,
        session=session,
        per_page=50,
    )

    request = session.get.call_args

    params = request.kwargs["params"]

    assert params["state"] == "all"
    assert params["since"] == SINCE
    assert params["sort"] == "updated"
    assert params["direction"] == "asc"
    assert params["per_page"] == 50

    assert request.kwargs["timeout"] == 30


# ============================================================
# TEST 07 - AUTHENTICATION HEADERS
# ============================================================

def test_authentication_headers(monkeypatch):

    monkeypatch.setattr(
        settings,
        "github_token",
        "test-token",
    )

    session = make_session([
        make_response(data=[])
    ])

    fetch_all_issues(
        since=SINCE,
        session=session,
    )

    headers = session.get.call_args.kwargs["headers"]

    assert headers["Authorization"] == "Bearer test-token"

    assert headers["Accept"] == "application/vnd.github+json"

    assert headers["X-GitHub-Api-Version"] == "2022-11-28"


# ============================================================
# TEST 08 - UNAUTHENTICATED REQUEST
# ============================================================

def test_unauthenticated_request(monkeypatch):

    monkeypatch.setattr(
        settings,
        "github_token",
        "",
    )

    session = make_session([
        make_response(data=[])
    ])

    fetch_all_issues(
        since=SINCE,
        session=session,
    )

    headers = session.get.call_args.kwargs["headers"]

    assert "Authorization" not in headers


# ============================================================
# TEST 09 - RETRY ON CONNECTION ERROR
# ============================================================

def test_retry_on_connection_error():

    session = make_session([
        requests.exceptions.ConnectionError(
            "Connection failed"
        ),
        make_response(
            data=[
                {"id": 301, "number": 30}
            ]
        ),
    ])

    waits = []

    result = fetch_all_issues(
        since=SINCE,
        session=session,
        sleep_fn=waits.append,
        base_delay=1,
    )

    assert len(result) == 1
    assert result[0]["id"] == 301
    assert session.get.call_count == 2
    assert waits == [1]


# ============================================================
# TEST 10 - RETRY ON TIMEOUT
# ============================================================

def test_retry_on_timeout():

    session = make_session([
        requests.exceptions.Timeout(
            "Request timed out"
        ),
        make_response(
            data=[
                {"id": 401, "number": 40}
            ]
        ),
    ])

    waits = []

    result = fetch_all_issues(
        since=SINCE,
        session=session,
        sleep_fn=waits.append,
        base_delay=1,
    )

    assert len(result) == 1
    assert result[0]["id"] == 401
    assert session.get.call_count == 2
    assert waits == [1]


# ============================================================
# TEST 11 - RETRY EXHAUSTION
# ============================================================

def test_retry_exhaustion():

    session = make_session([
        make_response(
            data={"message": "Server error"},
            status_code=500,
        )
        for _ in range(3)
    ])

    waits = []

    with pytest.raises((requests.HTTPError, RuntimeError)):

        fetch_all_issues(
            since=SINCE,
            session=session,
            sleep_fn=waits.append,
            max_retries=2,
            base_delay=1,
        )

    assert session.get.call_count == 3
    assert waits == [1, 2]


# ============================================================
# TEST 12 - LONG RATE LIMIT WAIT
# ============================================================

def test_long_rate_limit_wait():

    session = make_session([
        make_response(
            data={"message": "Rate limit exceeded"},
            status_code=429,
            headers={"Retry-After": "300"},
        )
    ])

    waits = []

    with pytest.raises(
        RuntimeError,
        match="Retry required after",
    ):

        fetch_all_issues(
            since=SINCE,
            session=session,
            sleep_fn=waits.append,
        )

    assert session.get.call_count == 1
    assert waits == []

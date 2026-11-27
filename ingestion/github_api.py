
import time

import requests

from config.settings import settings


def fetch_all_issues(
    since,
    session=None,
    sleep_fn=time.sleep,
    max_retries=4,
    base_delay=1,
    per_page=100,
):
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative")

    owns_session = session is None
    session = session if session is not None else requests.Session()

    url = settings.github_api_url

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if settings.github_token:
        headers["Authorization"] = (
            f"Bearer {settings.github_token}"
        )

    params = {
        "state": "all",
        "since": since,
        "sort": "updated",
        "direction": "asc",
        "per_page": per_page,
    }

    all_issues = []
    page_number = 1

    try:
        while url:
            for attempt in range(max_retries + 1):
                try:
                    response = session.get(
                        url,
                        headers=headers,
                        params=params,
                        timeout=30,
                    )

                except (
                    requests.exceptions.Timeout,
                    requests.exceptions.ConnectionError,
                ):
                    if attempt == max_retries:
                        raise

                    sleep_fn(base_delay * (2 ** attempt))
                    continue

                status = response.status_code

                rate_limited = (
                    status == 429
                    or (
                        status == 403
                        and (
                            response.headers.get(
                                "X-RateLimit-Remaining"
                            ) == "0"
                            or "Retry-After" in response.headers
                        )
                    )
                )

                retryable = (
                    rate_limited or 500 <= status < 600
                )

                if retryable:
                    if attempt == max_retries:
                        response.raise_for_status()

                    retry_after = response.headers.get(
                        "Retry-After"
                    )

                    reset_at = response.headers.get(
                        "X-RateLimit-Reset"
                    )

                    if retry_after and retry_after.isdigit():
                        delay = int(retry_after)

                    elif rate_limited and reset_at:
                        delay = max(
                            1, int(reset_at) - time.time() + 1
                        )

                    elif rate_limited:
                        delay = max(
                            60, base_delay * (2 ** attempt)
                        )

                    else:
                        delay = base_delay * (2 ** attempt)

                    # Avoid blocking the pipeline for a long time.
                    if delay > 120:
                        raise RuntimeError(
                            f"Retry required after {delay:.0f} seconds"
                        )

                    print(f"Retrying after {delay:.0f} seconds")
                    sleep_fn(delay)
                    continue

                response.raise_for_status()
                break

            records = response.json()

            if not isinstance(records, list):
                raise ValueError("Unexpected GitHub API response")

            issues = [
                record
                for record in records
                if "pull_request" not in record
            ]

            all_issues.extend(issues)

            print(
                f"Page {page_number}: "
                f"received={len(records)}, "
                f"issues={len(issues)}, "
                f"excluded_prs={len(records) - len(issues)}"
            )

            url = response.links.get("next", {}).get("url")

            # The next-page URL already contains query parameters.
            params = None
            page_number += 1

        return all_issues

    finally:
        if owns_session:
            session.close()

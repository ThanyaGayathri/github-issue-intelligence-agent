
import pandas as pd
import streamlit as st

from frontend.api_client import (
    get_pipeline_status,
    trigger_pipeline,
    get_quality,
    APIError,
)


@st.fragment(run_every="3s")
def pipeline_panel():

    try:
        status = get_pipeline_status()

    except APIError as exc:
        st.error(str(exc))
        return

    current_status = status.get(
        "status",
        "unknown",
    )

    previous_status = st.session_state.get(
        "previous_pipeline_status"
    )

    st.session_state.previous_pipeline_status = (
        current_status
    )

    # Detect pipeline completion automatically.
    if (
        previous_status == "running"
        and current_status != "running"
    ):

        if current_status == "success":

            st.session_state.last_data_refresh = (
                status.get("completed_at")
            )

        # Refresh the entire page, including
        # the quality results outside this fragment.
        st.rerun()

    left, right = st.columns([2, 1])

    with left:

        st.subheader("Pipeline Status")

    with right:

        if st.button(
            "Refresh Data",
            type="primary",
            disabled=current_status == "running",
            use_container_width=True,
        ):

            try:

                trigger_pipeline()

                st.session_state.previous_pipeline_status = (
                    "running"
                )

                st.rerun()

            except APIError as exc:

                st.error(str(exc))

    # Display current pipeline state.
    if current_status == "running":

        st.info(
            "Fetching new and updated GitHub issues. "
            "Please wait for ingestion and quality "
            "validation to complete."
        )

    elif current_status == "success":

        st.success(
            "Data refresh completed successfully. "
            "The database and dashboard are up to date "
            "with the latest successful ingestion."
        )

    elif current_status in {
        "failed",
        "interrupted",
    }:

        st.error(
            status.get("message")
            or "Pipeline execution failed."
        )

    else:

        st.info(
            "Click Refresh Data to retrieve "
            "new and updated GitHub issues."
        )

    # Pipeline execution metrics.
    c1, c2 = st.columns(2)

    c1.metric(
        "Pipeline Status",
        current_status.capitalize(),
    )

    elapsed = status.get(
        "elapsed_seconds"
    )

    c2.metric(
        "Execution Time",
        (
            f"{elapsed:.2f}s"
            if elapsed is not None
            else "N/A"
        ),
    )

    st.write(
        "Started at:",
        status.get("started_at")
        or "Not available",
    )

    st.write(
        "Completed at:",
        status.get("completed_at")
        or "Not available",
    )

    if current_status == "running":

        st.caption(
            "Pipeline status updates "
            "automatically every 3 seconds."
        )

    if current_status == "success":

        if st.button(
            "View Updated Dashboard",
            use_container_width=True,
        ):

            st.session_state.requested_page = (
                "Dashboard"
            )

            st.rerun()


def render_quality():

    st.subheader("Data Quality Results")

    try:

        status = get_pipeline_status()

        if status.get("status") == "running":

            st.info(
                "Quality results will refresh "
                "automatically after ingestion."
            )

            return

        quality = get_quality()

    except APIError as exc:

        st.error(str(exc))
        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Checks",
        quality["total_checks"],
    )

    c2.metric(
        "Passed Checks",
        quality["passed_checks"],
    )

    c3.metric(
        "Failed Checks",
        quality["failed_checks"],
    )

    if quality["status"] == "passed":

        st.success(
            "All data quality checks passed."
        )

    else:

        st.error(
            "Data quality validation failed."
        )

    checks = pd.DataFrame(
        quality["checks"]
    )

    checks["status"] = checks["passed"].map({
        True: "PASS",
        False: "FAIL",
    })

    st.dataframe(
        checks[
            [
                "check_name",
                "status",
                "violation_count",
            ]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "check_name": "Quality Check",
            "status": "Result",
            "violation_count": "Violations",
        },
    )


def render():

    st.title("Pipeline & Quality")

    st.caption(
        "Incremental GitHub ingestion "
        "and data quality monitoring."
    )

    pipeline_panel()

    st.divider()

    render_quality()

    st.divider()

    st.subheader("Pipeline Workflow")

    st.markdown(
        """
        1. Read the stored watermark.
        2. Fetch new and updated GitHub issues.
        3. Write the immutable NDJSON file.
        4. Update the watermark.
        5. Load records into PostgreSQL.
        6. Execute data quality checks.
        7. Refresh application analytics.
        """
    )

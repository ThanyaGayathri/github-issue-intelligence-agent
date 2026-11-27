
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import (
    get_evaluation,
    get_evaluation_status,
    trigger_evaluation,
    APIError,
)



@st.fragment(run_every="3s")
def evaluation_controls():

    try:

        status = get_evaluation_status()

    except APIError as exc:

        st.error(str(exc))
        return

    current_status = status.get(
        "status", "idle"
    )

    previous_status = st.session_state.get(
        "previous_evaluation_status"
    )

    st.session_state.previous_evaluation_status = (
        current_status
    )

    # Refresh the entire page when evaluation finishes.
    if (
        previous_status == "running"
        and current_status != "running"
    ):

        st.rerun()

    left, middle, right = st.columns([2, 1, 1])

    with left:

        st.subheader("Latest Evaluation Report")

    with middle:

        if st.button(
            "Run Evaluation",
            type="primary",
            disabled=current_status == "running",
            use_container_width=True,
        ):

            try:

                trigger_evaluation()

                st.session_state.previous_evaluation_status = (
                    "running"
                )

                st.rerun()

            except APIError as exc:

                st.error(str(exc))

    with right:

        if st.button(
            "Reload Results",
            disabled=current_status == "running",
            use_container_width=True,
        ):

            st.rerun()

    if current_status == "running":

        st.info(
            "Evaluation is running. "
            "The agent is answering all evaluation "
            "questions and comparing them with "
            "the expected SQL results."
        )

        st.caption(
            "Status updates automatically "
            "every 3 seconds."
        )

    elif current_status == "success":

        st.success(
            "Evaluation completed successfully. "
            "The latest results are displayed below."
        )

    elif current_status == "failed":

        st.error(
            status.get("message")
            or "Evaluation execution failed."
        )

    if status.get("elapsed_seconds") is not None:

        st.caption(
            f"Evaluation execution time: "
            f"{status['elapsed_seconds']:.2f}s"
        )



def render():

    st.title("Agent Evaluation")

    st.caption(
        "Measure agent accuracy, grounding "
        "and execution performance."
    )

    evaluation_controls()

    try:

        status = get_evaluation_status()

        if status.get("status") == "running":

            st.caption(
                "Waiting for the new evaluation report."
            )

            return

        report = get_evaluation()

    except APIError as exc:

        st.error(str(exc))
        return

    if report.get("status") == "not_evaluated":

        st.info(
            "No evaluation results available. "
            "Click Run Evaluation to begin."
        )

        return


    if report.get("status") == "invalidated":

        st.error(
            "The dataset changed during evaluation. "
            "Please rerun the evaluation."
        )

        return

    if not report.get("results"):
        st.warning("The report contains no results.")
        return

    st.caption(
        f"Repository: {report.get('repository', 'N/A')}"
        f" | Model: {report.get('model', 'N/A')}"
    )

    st.caption(
        f"Evaluated at: "
        f"{report.get('completed_at', 'N/A')}"
    )

    accuracy = report.get("accuracy_pct")

    # Evaluation summary.
    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Accuracy Score",
        f"{accuracy:.2f}%"
        if accuracy is not None else "N/A",
    )

    c2.metric(
        "Total Questions",
        report["total_questions"],
    )

    c3.metric(
        "Passed Questions",
        report["passed_questions"],
    )

    c4.metric(
        "Failed Questions",
        report["failed_questions"],
    )

    if accuracy is not None:
        st.progress(accuracy / 100)

    st.divider()

    # Execution performance.
    c1, c2, c3 = st.columns(3)

    tokens = report.get("total_agent_tokens")

    latency = report.get(
        "average_agent_latency_seconds"
    )

    c1.metric(
        "Total Agent Tokens",
        f"{tokens:,}" if tokens is not None else "N/A",
    )

    c2.metric(
        "Average Response Time",
        f"{latency:.2f}s"
        if latency is not None else "N/A",
    )

    c3.metric(
        "Evaluation Duration",
        f"{report['elapsed_seconds']:.2f}s",
    )

    st.divider()

    results = pd.DataFrame(report["results"])

    results["result"] = results["passed"].map({
        True: "PASS",
        False: "FAIL",
    })

    # Evaluation charts.
    left, right = st.columns(2)

    with left:

        st.subheader("Pass / Fail Distribution")

        distribution = pd.DataFrame({
            "Result": ["Passed", "Failed"],
            "Count": [
                report["passed_questions"],
                report["failed_questions"],
            ],
        })

        fig = px.pie(
            distribution,
            names="Result",
            values="Count",
            hole=0.6,
            color="Result",
            color_discrete_map={
                "Passed": "#16A34A",
                "Failed": "#DC2626",
            },
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    with right:

        st.subheader("Semantic Accuracy")

        fig = px.bar(
            results,
            x="id",
            y="semantic_score",
            color="result",
            color_discrete_map={
                "PASS": "#16A34A",
                "FAIL": "#DC2626",
            },
            labels={
                "id": "Question",
                "semantic_score": "Score",
            },
        )

        fig.update_yaxes(range=[0, 10])

        fig.add_hline(
            y=report.get(
                "semantic_pass_threshold", 8
            ),
            line_dash="dash",
            annotation_text="Pass threshold",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    st.divider()

    # Question-wise evaluation.
    st.subheader("Question-wise Results")

    filter_status = st.selectbox(
        "Filter Results",
        ["All", "PASS", "FAIL"],
    )

    filtered = results

    if filter_status != "All":

        filtered = results[
            results["result"] == filter_status
        ]

    st.dataframe(
        filtered[
            [
                "id",
                "question",
                "expected_answer",
                "actual_answer",
                "numeric_pass",
                "grounding_pass",
                "semantic_score",
                "result",
                "total_tokens",
                "elapsed_seconds",
            ]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "id": "Question ID",
            "question": "Question",
            "expected_answer": "Expected Answer",
            "actual_answer": "Agent Answer",
            "numeric_pass": "Numeric Accuracy",
            "grounding_pass": "SQL Grounding",
            "semantic_score": "Semantic Score",
            "result": "Result",
            "total_tokens": "Tokens",
            "elapsed_seconds": "Latency (s)",
        },
    )

    st.divider()

    # Token consumption chart.
    st.subheader("Token Consumption")

    fig = px.bar(
        results,
        x="id",
        y=["input_tokens", "output_tokens"],
        barmode="stack",
        labels={
            "id": "Question",
            "value": "Tokens",
            "variable": "Token Type",
        },
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )

    # Latency chart.
    st.subheader("Response Latency")

    fig = px.bar(
        results,
        x="id",
        y="elapsed_seconds",
        labels={
            "id": "Question",
            "elapsed_seconds": "Seconds",
        },
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )

    st.divider()

    # Detailed evaluation evidence.
    st.subheader("Detailed Evaluation Evidence")

    for item in filtered.to_dict("records"):

        with st.expander(
            f"{item['id']} | {item['result']} | "
            f"{item['question']}"
        ):

            st.markdown("**Expected Answer**")

            st.write(item["expected_answer"])

            st.markdown("**Agent Answer**")

            st.markdown(
                item["actual_answer"]
                or "No answer returned."
            )

            st.write(
                "Numeric Accuracy:",
                item["numeric_pass"],
            )

            st.write(
                "SQL Grounding:",
                item["grounding_pass"],
            )

            st.write(
                "Semantic Score:",
                item["semantic_score"],
            )

            st.markdown("**Executed SQL Queries**")

            for call in item.get("sql_calls", []):

                st.code(
                    call["sql"],
                    language="sql",
                )

                st.caption(
                    f"Execution Status: {call['status']}"
                )

            if item.get("error"):
                st.error(str(item["error"]))

    st.divider()

    # Download evaluation evidence.
    st.download_button(
        label="Download Evaluation Report",
        data=json.dumps(report, indent=2),
        file_name="evaluation_report.json",
        mime="application/json",
        use_container_width=True,
    )

    st.caption(
        "Results represent the dataset at evaluation "
        "time. Run a new evaluation after data changes "
        "to measure current accuracy. Agent token "
        "metrics exclude semantic judge consumption."
    )

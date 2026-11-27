
import pandas as pd
import streamlit as st

from frontend.api_client import (
    ask_agent,
    APIError,
)


SUGGESTED_QUESTIONS = [
    "How many open issues?",
    "How many issues were closed yesterday?",
    "Show daily issue activity for the last three days.",
    "What was yesterday's median resolution time?",
]


def display_execution_details(result):

    with st.expander("Execution Details"):

        metrics = result.get(
            "metrics",
            {},
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "SQL Calls",
            result.get(
                "sql_call_count",
                0,
            ),
        )

        c2.metric(
            "Total Tokens",
            metrics.get(
                "total_tokens",
                "N/A",
            ),
        )

        elapsed = result.get(
            "elapsed_seconds"
        )

        c3.metric(
            "Response Time",
            (
                f"{elapsed:.2f}s"
                if elapsed is not None
                else "N/A"
            ),
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Input Tokens",
            metrics.get(
                "input_tokens",
                "N/A",
            ),
        )

        c5.metric(
            "Output Tokens",
            metrics.get(
                "output_tokens",
                "N/A",
            ),
        )

        c6.metric(
            "Successful SQL Calls",
            result.get(
                "successful_sql_calls",
                0,
            ),
        )

        retrieval_time = result.get(
            "retrieval_time_seconds"
        )

        if retrieval_time is not None:

            st.caption(
                f"Knowledge retrieval time: "
                f"{retrieval_time:.3f} seconds"
            )

        sources = result.get(
            "knowledge_sources",
            [],
        )

        if sources:

            st.markdown(
                "**Retrieved Knowledge**"
            )

            source_df = pd.DataFrame(
                sources
            )

            st.dataframe(
                source_df,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "title": "Definition",
                    "score": st.column_config.NumberColumn(
                        "Relevance Score",
                        format="%.4f",
                    ),
                    "source": "Source",
                },
            )


def render():

    st.title("Ask Your Data")

    st.caption(
        "Ask natural-language questions about "
        "your ingested GitHub issues."
    )

    if "chat_messages" not in st.session_state:

        st.session_state.chat_messages = []

    if st.button("Clear Conversation"):

        st.session_state.chat_messages = []

        st.rerun()

    selected_question = None

    if not st.session_state.chat_messages:

        st.subheader("Suggested Questions")

        columns = st.columns(2)

        for index, question in enumerate(
            SUGGESTED_QUESTIONS
        ):

            with columns[index % 2]:

                if st.button(
                    question,
                    key=f"suggested_{index}",
                    use_container_width=True,
                ):

                    selected_question = question

    # Display previous messages.
    for message in st.session_state.chat_messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if "result" in message:

                display_execution_details(
                    message["result"]
                )

    typed_question = st.chat_input(
        "Ask about your GitHub issues...",
        max_chars=2000,
    )

    question = (
        typed_question
        or selected_question
    )

    if not question:

        return

    # Save and display the user's message.
    st.session_state.chat_messages.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message(
        "user"):

        st.markdown(question)

    # Execute the agent through FastAPI.
    with st.chat_message(
        "assistant"
    ):

        try:

            with st.spinner(
                "Retrieving knowledge and analyzing data..."
            ):

                result = ask_agent(
                    question
                )

            answer = result.get(
                "answer",
                "",
            )

            if not answer:

                answer = (
                    "The agent returned no answer."
                )

            st.markdown(answer)

            display_execution_details(
                result
            )

            st.session_state.chat_messages.append({
                "role": "assistant",
                "content": answer,
                "result": result,
            })

        except APIError as exc:

            st.error(str(exc))

            st.session_state.chat_messages.append({
                "role": "assistant",
                "content": str(exc),
            })

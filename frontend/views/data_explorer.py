
import pandas as pd
import streamlit as st

from frontend.api_client import (
    get_issues,
    APIError,
)


def render():

    st.title("Data Explorer")

    st.caption(
        "Search, filter and browse the latest "
        "version of ingested GitHub issues."
    )

    if "issue_page" not in st.session_state:

        st.session_state.issue_page = 1

    # ========================================================
    # FILTERS
    # ========================================================

    c1, c2, c3 = st.columns([1, 2, 1])

    with c1:

        state = st.selectbox(
            "Issue State",
            ["All", "Open", "Closed"],
        )

    with c2:

        search = st.text_input(
            "Search",
            placeholder="Search by title or author",
            max_chars=200,
        )

    with c3:

        page_size = st.selectbox(
            "Records per page",
            [10, 20, 50, 100],
            index=1,
        )

    current_filters = (
        state,
        search,
        page_size,
    )

    if (
        st.session_state.get("issue_filters")
        != current_filters
    ):

        st.session_state.issue_page = 1

        st.session_state.issue_filters = (
            current_filters
        )

    # ========================================================
    # RETRIEVE PAGINATED DATA
    # ========================================================

    try:

        with st.spinner("Loading issues..."):

            result = get_issues(
                page=st.session_state.issue_page,
                page_size=page_size,
                state=(
                    None
                    if state == "All"
                    else state.lower()
                ),
                search=search.strip() or None,
            )

    except APIError as exc:

        st.error(str(exc))
        return

    total = result["total"]

    total_pages = result["total_pages"]

    current_page = result["page"]

    if total_pages and current_page > total_pages:

        st.session_state.issue_page = (
            total_pages
        )

        st.rerun()

    issues = pd.DataFrame(
        result["issues"]
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Matching Issues",
        total,
    )

    c2.metric(
        "Current Page",
        current_page if total else 0,
    )

    c3.metric(
        "Total Pages",
        total_pages,
    )

    if issues.empty:

        st.info(
            "No issues match the selected filters."
        )

        return

    # ========================================================
    # FORMAT AND DISPLAY DATA
    # ========================================================

    for column in [
        "created_at",
        "updated_at",
        "closed_at",
    ]:

        issues[column] = pd.to_datetime(
            issues[column],
            errors="coerce",
            utc=True,
        )

    display_columns = [
        "issue_number",
        "title",
        "state",
        "author",
        "created_at",
        "updated_at",
        "closed_at",
        "comments_count",
        "issue_url",
    ]

    st.dataframe(
        issues[display_columns],
        hide_index=True,
        use_container_width=True,
        height=500,
        column_config={
            "issue_number": "Issue Number",
            "title": st.column_config.TextColumn(
                "Title",
                width="large",
            ),
            "state": "State",
            "author": "Author",
            "created_at": "Created (UTC)",
            "updated_at": "Updated (UTC)",
            "closed_at": "Closed (UTC)",
            "comments_count": "Comments",
            "issue_url": st.column_config.LinkColumn(
                "GitHub Link",
                display_text="View Issue",
                validate=(
                    r"^https://github\.com/"
                    r"microsoft/vscode/issues/\d+$"
                ),
            ),
        },
    )

    # ========================================================
    # PAGINATION
    # ========================================================

    first_record = (
        (current_page - 1) * page_size
    ) + 1

    last_record = min(
        current_page * page_size,
        total,
    )

    st.caption(
        f"Showing records {first_record} "
        f"to {last_record} of {total}"
    )

    left, center, right = st.columns(3)

    with left:

        if st.button(
            "Previous Page",
            disabled=current_page <= 1,
            use_container_width=True,
        ):

            st.session_state.issue_page -= 1

            st.rerun()

    with center:

        st.write(
            f"Page {current_page} of {total_pages}"
        )

    with right:

        if st.button(
            "Next Page",
            disabled=current_page >= total_pages,
            use_container_width=True,
        ):

            st.session_state.issue_page += 1

            st.rerun()

    # ========================================================
    # CSV DOWNLOAD
    # ========================================================

    export = issues.copy()

    # Protect spreadsheet users from formula injection
    # in externally supplied issue titles and authors.
    def safe_csv_value(value):

        if isinstance(value, str):

            if value.lstrip().startswith(
                ("=", "+", "-", "@")
            ):

                return "'" + value

        return value

    for column in export.select_dtypes(
        include=["object", "string"]
    ).columns:

        export[column] = export[column].map(
            safe_csv_value
        )

    csv_data = export.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Current Page as CSV",
        data=csv_data,
        file_name=(
            f"github_issues_page_{current_page}.csv"
        ),
        mime="text/csv",
    )

    st.caption(
        "Data source: clean.issue"
    )

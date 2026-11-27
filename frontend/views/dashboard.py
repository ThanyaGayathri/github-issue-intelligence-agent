
import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import (
    get_summary,
    get_daily,
    get_weekly,
    get_pipeline_status,
    APIError,
)


def format_number(value, decimals=0, suffix=""):

    if value is None:
        return "N/A"

    return f"{float(value):,.{decimals}f}{suffix}"


def render():

    st.title("Issue Analytics Dashboard")

    st.caption(
        "GitHub issue activity and SQL-backed KPIs"
    )
    
    
    left, right = st.columns([3, 1])

    with left:

        try:

            pipeline_status = get_pipeline_status()

            completed_at = pipeline_status.get(
                "completed_at"
            )

            if (
                pipeline_status.get("status") == "success"
                and completed_at
            ):

                refresh_time = pd.to_datetime(
                    completed_at,
                    utc=True,
                )

                st.caption(
                    "Last successful data refresh: "
                    + refresh_time.strftime(
                        "%d %b %Y, %H:%M:%S UTC"
                    )
                )

            else:

                st.caption(
                    "Latest successful backend refresh "
                    "timestamp unavailable."
                )

        except APIError as exc:

            st.warning(str(exc))

    with right:

        if st.button(
            "Reload Dashboard",
            use_container_width=True,
        ):

            st.rerun()


    st.info(
        "All metrics describe the ingested dataset. "
        "Calendar dates use UTC."
    )

    try:

        with st.spinner("Loading dashboard..."):

            summary = get_summary()

            daily = pd.DataFrame(
                get_daily()
            )

            weekly_response = get_weekly()

            weekly = pd.DataFrame(
                weekly_response["data"]
            )

    except APIError as exc:

        st.error(str(exc))
        return

    # ========================================================
    # SUMMARY KPI CARDS
    # ========================================================

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Issues",
        format_number(
            summary.get("total_issues")
        ),
    )

    col2.metric(
        "Open Issues",
        format_number(
            summary.get("open_issues")
        ),
    )

    col3.metric(
        "Closed Issues",
        format_number(
            summary.get("closed_issues")
        ),
    )

    col4.metric(
        "Closure Rate",
        format_number(
            summary.get("closure_rate_pct"),
            decimals=2,
            suffix="%",
        ),
    )

    st.divider()

    # ========================================================
    # ISSUE DISTRIBUTION
    # ========================================================

    st.subheader("Issue Distribution")

    distribution = pd.DataFrame({
        "State": ["Open", "Closed"],
        "Count": [
            summary.get("open_issues"),
            summary.get("closed_issues"),
        ],
    })

    if distribution["Count"].notna().all():

        fig = px.pie(
            distribution,
            names="State",
            values="Count",
            hole=0.55,
            color="State",
            color_discrete_map={
                "Open": "#2563EB",
                "Closed": "#16A34A",
            },
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+value",
        )

        fig.update_layout(
            height=350,
            margin=dict(
                t=20, b=20, l=20, r=20
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    st.divider()

    # ========================================================
    # DAILY KPI CHARTS
    # ========================================================

    st.subheader("Daily Issue Activity")

    st.caption(
        "Last three UTC calendar dates. "
        "Today's data is partial."
    )

    if daily.empty:

        st.warning("No daily data available.")

    else:

        daily["activity_date"] = pd.to_datetime(
            daily["activity_date"]
        )

        numeric_columns = [
            "created_issues",
            "closed_issues",
            "updated_issues",
            "median_days_to_close",
            "net_issue_change",
        ]

        for column in numeric_columns:

            daily[column] = pd.to_numeric(
                daily[column],
                errors="coerce",
            )

        fig = px.bar(
            daily,
            x="activity_date",
            y=[
                "created_issues",
                "closed_issues",
                "updated_issues",
            ],
            barmode="group",
            labels={
                "activity_date": "Date (UTC)",
                "value": "Issue Count",
                "variable": "Metric",
            },
            color_discrete_sequence=[
                "#2563EB",
                "#16A34A",
                "#F59E0B",
            ],
        )

        legend_names = {
            "created_issues": "Created",
            "closed_issues": "Closed",
            "updated_issues": "Updated",
        }

        fig.for_each_trace(
            lambda trace: trace.update(
                name=legend_names.get(
                    trace.name,
                    trace.name,
                )
            )
        )

        fig.update_xaxes(
            dtick=86400000,
            tickformat="%d %b",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        left, right = st.columns(2)

        with left:

            st.subheader(
                "Median Resolution Time"
            )

            fig = px.line(
                daily,
                x="activity_date",
                y="median_days_to_close",
                markers=True,
                labels={
                    "activity_date": "Date",
                    "median_days_to_close": "Days",
                },
            )

            fig.update_traces(
                connectgaps=False
            )

            fig.update_xaxes(
                dtick=86400000,
                tickformat="%d %b",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        with right:

            st.subheader("Net Issue Change")

            fig = px.bar(
                daily,
                x="activity_date",
                y="net_issue_change",
                labels={
                    "activity_date": "Date",
                    "net_issue_change": "Net Change",
                },
            )

            fig.update_traces(
                marker_color=[
                    "#2563EB" if value >= 0
                    else "#16A34A"
                    for value in daily[
                        "net_issue_change"
                    ]
                ]
            )

            fig.update_xaxes(
                dtick=86400000,
                tickformat="%d %b",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

        with st.expander("View daily KPI data"):

            st.dataframe(
                daily,
                hide_index=True,
                use_container_width=True,
            )

    st.divider()

    # ========================================================
    # WEEKLY KPI CHARTS
    # ========================================================

    st.subheader("Weekly Issue Activity")

    st.warning(
        weekly_response.get(
            "coverage_warning",
            "Historical coverage may be incomplete.",
        )
    )

    st.caption(
        "Zero recorded closures in an incompletely "
        "covered week do not establish zero "
        "repository activity."
    )

    if weekly.empty:

        st.warning("No weekly data available.")

    else:

        weekly["week_start"] = pd.to_datetime(
            weekly["week_start"]
        )

        weekly["median_days_to_close"] = (
            pd.to_numeric(
                weekly["median_days_to_close"],
                errors="coerce",
            )
        )

        fig = px.bar(
            weekly,
            x="week_start",
            y="closed_issues",
            labels={
                "week_start": "Week Starting",
                "closed_issues": "Closed Issues",
            },
        )

        baseline = summary.get(
            "eight_week_median_closures"
        )

        if baseline is not None:

            fig.add_hline(
                y=float(baseline),
                line_dash="dash",
                line_color="#F59E0B",
                annotation_text=(
                    "Provisional 8-week median"
                ),
            )

        fig.update_xaxes(
            dtick=604800000,
            tickformat="%d %b",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        fig = px.line(
            weekly,
            x="week_start",
            y="median_days_to_close",
            markers=True,
            labels={
                "week_start": "Week Starting",
                "median_days_to_close": (
                    "Median Resolution Days"
                ),
            },
        )

        fig.update_traces(
            connectgaps=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

        with st.expander("View weekly KPI data"):

            st.dataframe(
                weekly,
                hide_index=True,
                use_container_width=True,
            )

    st.subheader("Last Week Performance")

    st.caption(
        "Provisional metrics based on available "
        "historical data."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Last Week Closures",
        format_number(
            summary.get(
                "last_week_closed_issues"
            )
        ),
    )

    c2.metric(
        "8-Week Median Closures",
        format_number(
            summary.get(
                "eight_week_median_closures"
            ),
            decimals=2,
        ),
    )

    c3.metric(
        "Median Resolution Time",
        format_number(
            summary.get(
                "last_week_median_days_to_close"
            ),
            decimals=2,
            suffix=" days",
        ),
    )

    st.write(
        "Recorded performance status:",
        summary.get(
            "performance_status",
            "Unavailable",
        ),
    )

    st.caption(
        "Data source: PostgreSQL clean KPI views"
    )

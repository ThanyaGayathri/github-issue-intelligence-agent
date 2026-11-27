
import sys

from pathlib import Path

import streamlit as st


# Ensure project imports work when Streamlit
# executes this file directly.
BASE_DIR = Path(__file__).resolve().parents[1]

if str(BASE_DIR) not in sys.path:

    sys.path.insert(
        0,
        str(BASE_DIR),
    )


from frontend.styles import apply_styles

from frontend.api_client import (
    get_health,
    APIError,
)

from frontend.views import (
    dashboard,
    chat,
    data_explorer,
    pipeline_quality,
    evaluation,
)


st.set_page_config(
    page_title="GitHub Issue Intelligence",
    layout="wide",
    initial_sidebar_state="expanded",
)


apply_styles()


@st.cache_data(ttl=15, show_spinner=False)
def check_backend():

    try:

        return get_health()

    except APIError:

        return {
            "status": "unavailable"
        }



# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("GitHub Intelligence")

    st.caption("Issue Analytics Platform")

    st.divider()

    # Initialize navigation state.
    if "selected_page" not in st.session_state:

        st.session_state.selected_page = "Dashboard"

    # Handle navigation requests from other pages.
    if "requested_page" in st.session_state:

        st.session_state.selected_page = (
            st.session_state.pop("requested_page")
        )

    # Always execute the navigation widget.
    selected_page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Ask Your Data",
            "Data Explorer",
            "Pipeline & Quality",
            "Evaluation",
        ],
        key="selected_page",
        label_visibility="collapsed",
    )

    st.divider()

    st.markdown("**Repository**")

    st.write("microsoft/vscode")

    st.markdown("**Backend Status**")

    health = check_backend()

    if health.get("status") == "healthy":

        st.success("Connected")

        st.caption("Database: PostgreSQL")

        st.caption(
            "LLM Provider: "
            + health.get(
                "llm_provider",
                "Unknown",
            ).capitalize()
        )

    else:

        st.error("Backend Unavailable")

    if st.button(
        "Reload Application",
        use_container_width=True,
    ):

        check_backend.clear()

        st.rerun()

    st.divider()

    st.caption("Enterprise GPT Capstone")

    st.caption("GitHub Issue Intelligence Agent")


# ============================================================
# PAGE ROUTING
# ============================================================

pages = {
    "Dashboard": dashboard.render,
    "Ask Your Data": chat.render,
    "Data Explorer": data_explorer.render,
    "Pipeline & Quality": pipeline_quality.render,
    "Evaluation": evaluation.render,
}

pages[selected_page]()

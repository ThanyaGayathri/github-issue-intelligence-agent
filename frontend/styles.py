
import streamlit as st


def apply_styles():

    st.markdown(
        """
        <style>

        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1450px;
        }

        [data-testid="stMetric"] {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 18px;
        }

        [data-testid="stMetricLabel"] {
            font-size: 14px;
        }

        [data-testid="stMetricValue"] {
            font-weight: 650;
        }

        [data-testid="stSidebar"] {
            border-right: 1px solid #E2E8F0;
        }

        h1, h2, h3 {
            letter-spacing: -0.5px;
        }

        footer {
            visibility: hidden;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

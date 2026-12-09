"""Global FinSense AI frontend styling."""

import streamlit as st


def apply_theme():

    st.markdown(
        """
        <style>

        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            max-width: 1600px;
        }

        [data-testid="stSidebar"] {
            background-color: #131E30;
            border-right: 1px solid #263449;
        }

        [data-testid="stSidebar"] hr {
            margin: 0.8rem 0;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(
                145deg, #172338, #111B2C
            );
            border: 1px solid #2B3B52;
            border-radius: 14px;
            padding: 18px;
            min-height: 110px;
        }

        [data-testid="stMetricLabel"] {
            color: #94A3B8;
            font-weight: 500;
        }

        [data-testid="stMetricValue"] {
            color: #F1F5F9;
            font-size: clamp(1.2rem, 2vw, 1.9rem);
            font-weight: 700;
        }

        [data-testid="stSidebar"] [role="radiogroup"] {
            gap: 5px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
            padding: 7px 10px;
            border-radius: 8px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background-color: #203149;
        }

        [data-testid="stButton"] button {
            border-radius: 9px;
            font-weight: 500;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid #263449;
            border-radius: 10px;
        }

        [data-testid="stExpander"] {
            border-radius: 10px;
        }

        [data-testid="stPlotlyChart"] {
            border: 1px solid #263449;
            border-radius: 12px;
            padding: 8px;
        }

        h1 {
            font-weight: 750 !important;
            letter-spacing: -0.8px;
        }

        h2, h3 {
            letter-spacing: -0.3px;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

"""Minimal professional FinSense frontend theme."""

import streamlit as st


def apply_theme():
    st.markdown(
        """
        <style>

        .block-container {
            max-width: 1440px;
            padding: 2.5rem 3rem 3rem;
        }

        [data-testid="stHeader"] {
            background: #FFFFFF;
        }

        [data-testid="stSidebar"] {
            background: #F5F6F5;
            border-right: 1px solid #E2E5E2;
        }

        [data-testid="stSidebar"] hr {
            margin: 0.7rem 0;
            border-color: #E2E5E2;
        }

        h1 {
            font-size: 2rem !important;
            font-weight: 650 !important;
            letter-spacing: -0.8px;
        }

        h2 {
            font-size: 1.4rem !important;
            font-weight: 600 !important;
        }

        h3 {
            font-size: 1.1rem !important;
            font-weight: 600 !important;
        }

        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E5E2;
            border-radius: 8px;
            padding: 18px;
            min-height: 100px;
        }

        [data-testid="stMetricLabel"] {
            color: #646D67;
            font-weight: 500;
        }

        [data-testid="stMetricValue"] {
            color: #202522;
            font-size: clamp(1.25rem, 2vw, 1.8rem);
            font-weight: 600;
            letter-spacing: -0.5px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] {
            gap: 3px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
            padding: 9px 12px;
            border-radius: 6px;
            width: 100%;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: #E9EDE9;
        }

        [data-testid="stSidebar"] label:has(input:checked) {
            background: #E1E7E2;
        }

        [data-testid="stButton"] button,
        [data-testid="stFormSubmitButton"] button {
            border-radius: 6px;
            font-weight: 500;
            min-height: 40px;
            box-shadow: none;
        }

        [data-testid="stDataFrame"],
        [data-testid="stExpander"] {
            border-radius: 8px;
        }

        [data-testid="stPlotlyChart"] {
            border: 1px solid #E2E5E2;
            border-radius: 8px;
            padding: 12px;
        }

        [data-testid="stCaptionContainer"] {
            color: #68716B;
        }

        [data-testid="stFileUploaderDropzone"] {
            border: 1px dashed #B8C1BA;
            border-radius: 8px;
            background: #F8F9F8;
        }

        [data-testid="stTabs"] button {
            font-weight: 500;
        }

        @media (max-width: 768px) {
            .block-container {
                padding: 1.5rem 1rem;
            }
        }


        /* Compact workspace layout */
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }

        [data-testid="stSidebar"] {
            min-width: 240px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] {
            gap: 2px;
        }

        [data-testid="stSidebar"] [role="radiogroup"] label {
            padding: 8px 12px;
            min-height: 36px;
            cursor: pointer;
        }

        /* Navigation without visible radio circles */
        [data-testid="stSidebar"] [role="radiogroup"]
        label > div:first-child {
            position: absolute;
            opacity: 0;
            width: 1px;
        }

        [data-testid="stSidebar"] label:has(input:checked) {
            background: #E2E8E3;
            font-weight: 600;
        }

        [data-testid="stSidebar"] label:focus-within {
            outline: 2px solid #344E41;
            outline-offset: 2px;
        }

        /* Improve secondary text readability */
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p {
            color: #626B65 !important;
            opacity: 1 !important;
            font-size: 0.85rem;
        }

        /* Compact metric cards */
        [data-testid="stMetric"] {
            min-height: 90px;
            padding: 14px 16px;
            border-radius: 8px;
        }

        [data-testid="stVerticalBlock"] {
            gap: 0.85rem;
        }

        [data-testid="stAlert"] {
            border-radius: 6px;
        }

        [data-testid="stAlert"] p {
            font-size: 0.88rem;
        }

        [data-testid="stSidebar"] hr {
            margin: 0.4rem 0;
        }

        [data-testid="stButton"] button {
            transition: background-color 120ms ease;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid #E2E5E2;
        }

        h1 {
            font-size: 1.85rem !important;
        }

</style>
        """,
        unsafe_allow_html=True,
    )

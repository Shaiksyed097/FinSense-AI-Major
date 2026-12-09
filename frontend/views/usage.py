"""Authenticated personal GenAI usage dashboard."""

import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error

from frontend.components.usage_metrics import (
    render_usage_metrics,
    render_budget_metrics,
    render_accounting_notes,
)


def render_usage(client):

    st.title("Usage & Budget")

    st.caption(
        "Monitor your daily GenAI provider activity, "
        "reported tokens and personal token allowance."
    )

    st.info(
        "Personal scope: this workspace includes "
        "your usage across all financial accounts."
    )

    st.button(
        "Refresh Usage",
        key="refresh_personal_usage",
    )

    try:

        with st.spinner(
            "Loading personal usage and budget..."
        ):

            result = client.usage()

        usage = result["usage"]
        budget = result["budget"]

        render_usage_metrics(usage)

        st.divider()

        render_budget_metrics(budget)

        st.divider()

        render_accounting_notes()

        with st.expander("Raw personal usage response"):

            st.json(result)

    except APIError as error:

        handle_api_error(error)

    except (KeyError, ValueError, TypeError):

        st.error(
            "The usage response does not match "
            "the expected accounting contract."
        )

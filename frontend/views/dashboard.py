"""Account-specific financial overview dashboard."""

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error
from frontend.components.account_selector import select_active_account
from frontend.views.analytics import render_summary


def render_system_readiness(client):

    with st.expander("System readiness", expanded=False):

        try:

            health = client.health()

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Backend Status",
                health.get("status", "UNKNOWN"),
            )

            c2.metric(
                "Supported Categories",
                health.get("num_categories", 0),
            )

            c3.metric(
                "API Version",
                health.get("version", "Unknown"),
            )

            checks = {
                "Database connection":
                    "database_connected",
                "Classical ML metadata":
                    "classical_metadata_available",
                "Transformer weights":
                    "transformer_weights_available",
                "Confidence calibration":
                    "calibration_config_available",
            }

            for label, key in checks.items():

                if health.get(key):
                    st.success(f"{label}: Available")
                else:
                    st.warning(f"{label}: Unavailable")

            st.caption(
                "Artifact availability does not independently "
                "verify successful model inference."
            )

        except APIError as error:

            handle_api_error(error)


def render_recent_transactions(client, account_id):

    st.subheader("Recent transactions")

    result = client.transactions(
        account_id,
        offset=0,
        limit=10,
    )

    transactions = result.get("transactions", [])

    if not transactions:

        st.info("No transactions available.")

        return

    df = pd.DataFrame(transactions)

    columns = {
        "transaction_date": "Date",
        "transaction_text": "Description",
        "category": "Category",
        "amount": "Amount (INR)",
        "transaction_type": "Direction",
        "classification_status": "Status",
    }

    available = [
        column
        for column in columns
        if column in df.columns
    ]

    if "amount" in df.columns:

        df["amount"] = pd.to_numeric(
            df["amount"],
            errors="coerce",
        )

    st.dataframe(
        df[available].rename(columns=columns),
        hide_index=True,
        width="stretch",
        column_config={
            "Amount (INR)": st.column_config.NumberColumn(
                format="%.2f"
            )
        },
    )

    st.caption(
        "Showing up to 10 transactions returned by the API. "
        "Open Transactions for detailed filtering and review."
    )


def render_dashboard(client, user):

    st.title("Financial Dashboard")

    st.caption(
        f"Welcome, {user['full_name']}. "
        "Your intelligent financial workspace."
    )

    account_id = select_active_account(
        client,
        key="dashboard_account_selector",
    )

    if not account_id:

        st.info(
            "Create a financial account and upload a bank "
            "statement to activate your dashboard."
        )

        render_system_readiness(client)

        return

    st.button(
        "Refresh Dashboard",
        key="refresh_financial_dashboard",
    )

    try:

        with st.spinner("Loading financial overview..."):

            result = client.summary(account_id)

        if result.get("status") == "SUCCESS":

            render_summary(result)

            st.divider()

            render_recent_transactions(
                client,
                account_id,
            )

        else:

            st.info(
                "This account does not contain financial "
                "transactions yet. Upload a CSV, Excel or "
                "PDF statement from the Statements workspace."
            )

        st.divider()

        st.subheader("Explore financial intelligence")

        c1, c2, c3 = st.columns(3)

        with c1:

            st.markdown("**Anomaly Detection**")

            st.caption(
                "Review unusual financial activity "
                "using the Analytics workspace."
            )

        with c2:

            st.markdown("**Recurring Payments**")

            st.caption(
                "Identify qualifying subscriptions, "
                "recurring income and regular payments."
            )

        with c3:

            st.markdown("**Expense Forecasting**")

            st.caption(
                "Estimate future monthly debits "
                "when sufficient history is available."
            )

        st.info(
            "Use the AI Assistant for grounded financial "
            "insights. External AI processing is optional."
        )

    except APIError as error:

        handle_api_error(error)

    st.divider()

    render_system_readiness(client)

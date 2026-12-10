"""Financial account management view."""

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error


ACCOUNT_TYPES = {
    "Savings": "SAVINGS",
    "Current": "CURRENT",
    "Credit Card": "CREDIT_CARD",
    "Wallet": "WALLET",
    "Other": "OTHER",
}


def render_create_account(client):

    with st.container(border=True):

        st.subheader("Create financial account")

        with st.form(
            "create_account_form",
            clear_on_submit=True,
        ):

            name = st.text_input(
                "Account name",
                placeholder="e.g. SBI Savings",
                max_chars=120,
            )

            account_type = st.selectbox(
                "Account type",
                list(ACCOUNT_TYPES),
            )

            st.caption("Currency: INR")

            allow_external = st.checkbox(
                "Enable AI contextual autocorrection",
                value=False,
                help=(
                    "Allows the entered account name to be "
                    "sent to an external AI provider for "
                    "spelling correction."
                ),
            )

            submitted = st.form_submit_button(
                "Create Account",
                type="primary",
                width="stretch",
            )

        if not submitted:
            return

        name = " ".join(name.split())

        original_name = name

        spelling = {
            "was_corrected": False,
            "corrected_text": name,
        }

        if len(name) < 2:

            st.warning(
                "Account name must contain at least 2 characters."
            )
            return

        try:

            with st.spinner("Checking spelling and creating account..."):

                spelling = client.spellcheck(
                    name,
                    mode="financial",
                    allow_external=allow_external,
                )

                name = spelling["corrected_text"]

                if not 2 <= len(name) <= 120:
                    st.warning("Invalid corrected account name.")
                    return

                account = client.create_account(
                    name=name,
                    account_type=ACCOUNT_TYPES[account_type],
                )

            st.session_state["selected_account_id"] = (
                account["id"]
            )

            st.session_state["account_notice"] = (
                (
                    f"Account created successfully. "
                    f"Spelling corrected: {original_name} -> {name}"
                    if spelling["was_corrected"]
                    else "Financial account created successfully."
                )
            )

            st.rerun()

        except APIError as error:

            handle_api_error(error)


def render_account_details(client, account_id):

    try:

        account = client.account(account_id)

    except APIError as error:

        handle_api_error(error)
        return

    with st.container(border=True):

        st.subheader("Account details")

        col1, col2 = st.columns(2)

        with col1:

            st.write("**Account name**")
            st.write(account["name"])

            st.write("**Account type**")
            st.write(account["account_type"])

        with col2:

            st.write("**Currency**")
            st.write(account["currency"])

            st.write("**Status**")

            if account["is_active"]:
                st.success("Active")
            else:
                st.warning("Inactive")

        st.caption(
            f"Account ID: {account['id']}"
        )

        st.caption(
            f"Created: {account['created_at']}"
        )

        if not account["is_active"]:
            return

        with st.expander("Deactivate account"):

            st.warning(
                "Deactivation disables the account. "
                "This interface does not provide reactivation."
            )

            with st.form(
                f"deactivate_{account_id}"
            ):

                confirmed = st.checkbox(
                    "I confirm that I want to deactivate this account."
                )

                submitted = st.form_submit_button(
                    "Deactivate Account"
                )

            if submitted:

                if not confirmed:

                    st.warning(
                        "Confirmation is required."
                    )
                    return

                try:

                    client.deactivate_account(
                        account_id
                    )

                    if (
                        st.session_state.get(
                            "selected_account_id"
                        ) == account_id
                    ):

                        st.session_state[
                            "selected_account_id"
                        ] = None

                    st.session_state["account_notice"] = (
                        "Account deactivated successfully."
                    )

                    st.rerun()

                except APIError as error:

                    handle_api_error(error)


def render_accounts(client):

    st.title("Accounts")

    st.caption(
        "Manage your personal financial accounts."
    )

    notice = st.session_state.pop(
        "account_notice", None
    )

    if notice:
        st.success(notice)

    try:

        accounts = client.accounts()

    except APIError as error:

        handle_api_error(error)
        return

    active_accounts = [
        account for account in accounts
        if account["is_active"]
    ]

    active_ids = [
        account["id"]
        for account in active_accounts
    ]

    if (
        st.session_state.get("selected_account_id")
        not in active_ids
    ):

        st.session_state["selected_account_id"] = (
            active_ids[0] if active_ids else None
        )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Accounts",
        len(accounts),
    )

    col2.metric(
        "Active Accounts",
        len(active_accounts),
    )

    col3.metric(
        "Inactive Accounts",
        len(accounts) - len(active_accounts),
    )

    st.divider()

    render_create_account(client)

    st.divider()

    st.subheader("Your accounts")

    if not accounts:

        st.info(
            "No financial accounts yet. "
            "Create your first account above."
        )
        return

    rows = [
        {
            "Account": account["name"],
            "Type": account["account_type"],
            "Currency": account["currency"],
            "Status": (
                "Active"
                if account["is_active"]
                else "Inactive"
            ),
        }
        for account in accounts
    ]

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch",
    )

    if active_accounts:

        active_lookup = {
            account["id"]: account
            for account in active_accounts
        }

        selected_id = st.selectbox(
            "Active workspace account",
            options=active_ids,
            index=active_ids.index(
                st.session_state["selected_account_id"]
            ),
            format_func=lambda value: (
                f"{active_lookup[value]['name']} "
                f"({active_lookup[value]['account_type']})"
            ),
        )

        st.session_state["selected_account_id"] = (
            selected_id
        )

        st.caption(
            "This account will be used by other "
            "financial workspace modules."
        )

    else:

        st.warning(
            "No active accounts are available."
        )

    account_lookup = {
        account["id"]: account
        for account in accounts
    }

    detail_id = st.selectbox(
        "Inspect account",
        options=list(account_lookup),
        format_func=lambda value: (
            f"{account_lookup[value]['name']} "
            f"({account_lookup[value]['account_type']}) "
            f"[{value[:8]}]"
        ),
    )

    render_account_details(client, detail_id)

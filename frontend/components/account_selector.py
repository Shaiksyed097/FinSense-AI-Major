"""Shared financial account selector."""

import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error


def select_active_account(client, key):

    try:

        accounts = client.accounts()

    except APIError as error:

        handle_api_error(error)
        return None

    active = {
        account["id"]: account
        for account in accounts
        if account["is_active"]
    }

    if not active:

        st.session_state["selected_account_id"] = None

        st.warning(
            "No active financial accounts available. "
            "Create an account from the Accounts workspace."
        )

        return None

    ids = list(active)

    current = st.session_state.get(
        "selected_account_id"
    )

    if current not in active:
        current = ids[0]

    if st.session_state.get(key) != current:
        st.session_state[key] = current

    def update_selection():

        st.session_state["selected_account_id"] = (
            st.session_state[key]
        )

    selected = st.selectbox(
        "Active financial account",
        options=ids,
        format_func=lambda value: (
            f"{active[value]['name']} "
            f"({active[value]['account_type']})"
        ),
        key=key,
        on_change=update_selection,
    )

    st.session_state["selected_account_id"] = selected

    return selected

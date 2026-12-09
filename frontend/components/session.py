"""Authentication session management for FinSense AI."""

import time

import streamlit as st

from frontend.api_client import APIClient, APIError


def initialize_session():

    defaults = {
        "access_token": None,
        "current_user": None,
        "token_expires_at": 0.0,
        "selected_account_id": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def save_session(payload):

    token = payload["access_token"]
    user = payload["user"]
    expires_in = int(payload["expires_in"])

    if not token or expires_in <= 0:
        raise ValueError("Invalid authentication response.")

    if not user.get("is_active"):
        raise ValueError("This user account is inactive.")

    clear_session()

    st.session_state["access_token"] = token
    st.session_state["current_user"] = user
    st.session_state["token_expires_at"] = (
        time.time() + expires_in
    )


def clear_session():

    st.session_state.clear()
    initialize_session()


def is_authenticated():

    initialize_session()

    if not st.session_state["access_token"]:
        return False

    if not st.session_state["current_user"]:
        clear_session()
        return False

    if time.time() >= st.session_state["token_expires_at"]:
        clear_session()
        return False

    return True


def get_current_user():

    if not is_authenticated():
        return None

    return st.session_state["current_user"]


def is_admin():

    user = get_current_user()

    return bool(
        user
        and str(user.get("role", "")).upper() == "ADMIN"
    )


def get_api_client():

    if not is_authenticated():
        raise APIError(
            "Please sign in to continue.",
            status_code=401,
        )

    return APIClient(
        token=st.session_state["access_token"]
    )


def handle_api_error(error):

    if error.status_code == 401:

        clear_session()

        st.session_state["auth_notice"] = (
            "Your session has expired. Please sign in again."
        )

        st.rerun()

    elif error.status_code == 403:

        st.error(
            "You do not have permission to perform this action."
        )

    else:

        st.error(str(error))

        if error.request_id:
            st.caption(
                f"Request ID: {error.request_id}"
            )


def logout():

    clear_session()
    st.rerun()

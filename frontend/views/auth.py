"""Login and registration interface for FinSense AI."""

import streamlit as st

from frontend.api_client import APIClient, APIError
from frontend.components.session import save_session


def show_auth_error(error):

    st.error(str(error))

    if error.request_id:
        st.caption(f"Request ID: {error.request_id}")


def render_login():

    st.subheader("Welcome back")

    st.caption(
        "Sign in to your financial workspace."
    )

    with st.form("login_form", clear_on_submit=True):

        email = st.text_input(
            "Email address",
            placeholder="you@example.com",
            max_chars=254,
        )

        password = st.text_input(
            "Password",
            type="password",
            max_chars=128,
        )

        submitted = st.form_submit_button(
            "Sign In",
            type="primary",
            width="stretch",
        )

    if not submitted:
        return

    if not email.strip() or not password:
        st.warning("Enter your email and password.")
        return

    try:

        with st.spinner("Signing in..."):

            payload = APIClient().login(
                email=email.strip(),
                password=password,
            )

            save_session(payload)

        st.rerun()

    except APIError as error:

        show_auth_error(error)

    except (KeyError, TypeError, ValueError):

        st.error(
            "Unable to establish a valid session."
        )


def render_registration():

    st.subheader("Create your account")

    st.caption(
        "Start your personal financial workspace."
    )

    with st.form(
        "registration_form",
        clear_on_submit=True,
    ):

        full_name = st.text_input(
            "Full name",
            max_chars=120,
        )

        email = st.text_input(
            "Email address",
            placeholder="you@example.com",
            max_chars=254,
        )

        password = st.text_input(
            "Password",
            type="password",
            max_chars=128,
            help="Use at least 12 characters.",
        )

        confirm_password = st.text_input(
            "Confirm password",
            type="password",
            max_chars=128,
        )

        submitted = st.form_submit_button(
            "Create Account",
            type="primary",
            width="stretch",
        )

    if not submitted:
        return

    name = " ".join(full_name.split())

    if len(name) < 2:

        st.warning("Enter a valid full name.")
        return

    if not email.strip():

        st.warning("Enter your email address.")
        return

    if len(password) < 12 or not password.strip():

        st.warning(
            "Password must contain at least 12 characters."
        )
        return

    if len(password.encode("utf-8")) > 512:

        st.warning("Password exceeds the allowed size.")
        return

    if password != confirm_password:

        st.warning("Passwords do not match.")
        return

    try:

        with st.spinner("Creating your account..."):

            APIClient().register(
                email=email.strip(),
                full_name=name,
                password=password,
            )

        st.success(
            "Account created successfully. "
            "Open the Sign In tab to continue."
        )

    except APIError as error:

        show_auth_error(error)


def render_auth():

    st.title("FinSense AI 2.0")

    st.caption(
        "Intelligent Personal Finance "
        "& Transaction Analytics"
    )

    notice = st.session_state.pop(
        "auth_notice", None
    )

    if notice:
        st.warning(notice)

    _, center, _ = st.columns([1, 2, 1])

    with center:

        with st.container(border=True):

            login_tab, register_tab = st.tabs(
                ["Sign In", "Create Account"]
            )

            with login_tab:
                render_login()

            with register_tab:
                render_registration()

        st.caption(
            "JWT Authentication | Argon2id | "
            "Account Isolation"
        )

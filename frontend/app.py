"""FinSense AI 2.0 Streamlit application."""

import sys
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from frontend.config import APP_NAME, APP_VERSION
from frontend.theme import apply_theme
from frontend.api_client import APIClient, APIError

from frontend.components.session import (
    initialize_session,
    is_authenticated,
    get_current_user,
    get_api_client,
    is_admin,
    handle_api_error,
    logout,
)

from frontend.views.auth import render_auth
from frontend.views.dashboard import render_dashboard
from frontend.views.accounts import render_accounts
from frontend.views.statements import render_statements
from frontend.views.transactions import render_transactions
from frontend.views.nlp_lab import render_nlp_lab
from frontend.views.analytics import render_analytics
from frontend.views.assistant import render_assistant
from frontend.views.model_evaluation import render_model_evaluation
from frontend.views.usage import render_usage
from frontend.views.admin import render_admin


st.set_page_config(
    page_title=f"{APP_NAME} 2.0",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded",
)


PAGES = [
    "Dashboard",
    "Accounts",
    "Statements",
    "Transactions",
    "NLP Lab",
    "Analytics",
    "AI Assistant",
    "Model Evaluation",
    "Usage & Budget",
]


def render_sidebar(user):

    with st.sidebar:

        st.title("FinSense AI")

        st.caption(f"Version {APP_VERSION}")

        st.divider()

        st.subheader(user["full_name"])

        st.caption(user["email"])

        st.caption(
            f"Role: {user['role'].upper()}"
        )

        st.divider()

        pages = list(PAGES)

        if is_admin():
            pages.append("Admin")

        page = st.radio(
            "Workspace",
            pages,
            key="workspace_navigation",
        )

        st.divider()

        if st.button(
            "Sign Out",
            width="stretch",
        ):
            logout()

        st.caption(
            "Intelligent Personal Finance"
        )

    return page




def render_pending_page(page):

    st.title(page)

    st.info(
        "This module is under development. "
        "Its backend functionality is available, "
        "but frontend integration is pending."
    )


def main():

    apply_theme()

    initialize_session()

    if not is_authenticated():

        render_auth()

        return

    client = get_api_client()

    try:

        user = client.me()

        if not user.get("is_active"):

            logout()
            return

        st.session_state["current_user"] = user

    except APIError as error:

        handle_api_error(error)

        if st.button("Sign Out"):
            logout()

        return

    page = render_sidebar(user)

    if page == "Dashboard":

        render_dashboard(client, user)

    elif page == "Accounts":

        render_accounts(client)

    elif page == "Statements":

        render_statements(client)

    elif page == "Transactions":

        render_transactions(client)

    elif page == "NLP Lab":

        render_nlp_lab(client)

    elif page == "Analytics":

        render_analytics(client)

    elif page == "AI Assistant":

        render_assistant(client)

    elif page == "Model Evaluation":

        render_model_evaluation(client)

    elif page == "Usage & Budget":

        render_usage(client)

    elif page == "Admin":

        render_admin(client)

    else:

        render_pending_page(page)


if __name__ == "__main__":
    main()

"""Administrator-only system and GenAI monitoring."""

import streamlit as st

from frontend.api_client import APIError

from frontend.components.session import (
    is_admin,
    handle_api_error,
)

from frontend.components.usage_metrics import (
    render_usage_metrics,
    render_budget_metrics,
    render_accounting_notes,
)


def render_system_health(client):

    st.subheader("Backend system health")

    try:

        health = client.health()

    except APIError as error:

        handle_api_error(error)

        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Backend Status",
        health.get("status", "Unavailable"),
    )

    c2.metric(
        "API Version",
        health.get("version", "Unavailable"),
    )

    c3.metric(
        "Transaction Categories",
        health.get("num_categories", "Unavailable"),
    )

    checks = {
        "Database Connection":
            health.get("database_connected"),

        "Classical Model Metadata":
            health.get("classical_metadata_available"),

        "Transformer Weights":
            health.get("transformer_weights_available"),

        "Calibration Configuration":
            health.get("calibration_config_available"),
    }

    columns = st.columns(2)

    for index, (label, ready) in enumerate(checks.items()):

        with columns[index % 2]:

            if ready is True:

                st.success(label + ": Available")

            elif ready is False:

                st.error(label + ": Unavailable")

            else:

                st.warning(label + ": Unknown")

    st.caption(
        "Artifact availability checks do not independently "
        "verify model inference or external provider health."
    )

    with st.expander("Raw system health response"):

        st.json(health)


def render_global_monitoring(client):

    st.subheader("Application-wide GenAI monitoring")

    with st.spinner("Loading global usage and budget..."):

        usage_result = client.admin_usage()

        budget_result = client.admin_budget()

    if (
        usage_result.get("scope") != "GLOBAL"
        or budget_result.get("scope") != "GLOBAL"
    ):

        st.error(
            "Unexpected monitoring response scope."
        )

        return

    usage = usage_result["usage"]

    budget = budget_result["budget"]

    if usage.get("date_utc") != budget.get("date_utc"):

        st.warning(
            "Usage and budget accounting dates differ. "
            "Refresh the dashboard before comparing them."
        )

    render_usage_metrics(usage)

    st.divider()

    render_budget_metrics(budget)

    st.caption(
        "This budget applies across all users. "
        "The current endpoints provide read-only monitoring."
    )

    st.divider()

    render_accounting_notes()

    with st.expander("Raw global usage response"):

        st.json(usage_result)

    with st.expander("Raw global budget response"):

        st.json(budget_result)


def render_admin(client):

    st.title("Administration")

    if not is_admin():

        st.error(
            "Administrator privileges are required."
        )

        return

    st.caption(
        "System readiness, application-wide GenAI "
        "usage and daily token budget monitoring."
    )

    st.info(
        "Administrator workspace. Global monitoring "
        "requests are independently authorized by the backend."
    )

    st.button(
        "Refresh Administration Dashboard",
        key="refresh_admin_dashboard",
    )

    section = st.radio(
        "Administration workspace",
        [
            "Global Usage & Budget",
            "System Health",
            "Model Configuration",
        ],
        horizontal=True,
        key="admin_workspace_section",
    )

    try:

        if section == "Global Usage & Budget":

            render_global_monitoring(client)

        elif section == "System Health":

            render_system_health(client)

        else:

            st.subheader("Deployed model configuration")

            metadata = client.models()

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Model Version",
                metadata.get(
                    "model_version",
                    "Unavailable",
                ),
            )

            c2.metric(
                "Primary Model",
                metadata.get(
                    "primary_model",
                    "Unavailable",
                ),
            )

            c3.metric(
                "Secondary Model",
                metadata.get(
                    "secondary_model",
                    "Unavailable",
                ),
            )

            st.write(
                "**Supported prediction modes:**",
                ", ".join(
                    metadata.get("supported_modes", [])
                ),
            )

            st.write(
                "**Evaluation data:**",
                metadata.get(
                    "evaluation_data",
                    "Unavailable",
                ),
            )

            with st.expander("Raw model configuration"):

                st.json(metadata)

    except APIError as error:

        handle_api_error(error)

    except (KeyError, ValueError, TypeError):

        st.error(
            "The monitoring response does not match "
            "the expected administrator contract."
        )

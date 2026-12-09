"""Bank statement upload and processing history."""

import pandas as pd
import streamlit as st

from frontend.api_client import APIError

from frontend.config import (
    ROOT,
    MAX_UPLOAD_BYTES,
    SUPPORTED_FORMATS,
    PREDICTION_MODES,
)

from frontend.components.session import handle_api_error

from frontend.components.account_selector import (
    select_active_account,
)


DEMO_PATH = (
    ROOT
    / "data"
    / "evaluation"
    / "statements"
    / "sample_statement.csv"
)


def render_processing_result(result):

    st.success("Statement processed successfully.")

    total = result["total_rows"]
    accepted = result["accepted_rows"]
    rejected = result["rejected_rows"]

    acceptance = (
        accepted / total * 100
        if total else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Rows", total)
    c2.metric("Accepted Rows", accepted)
    c3.metric("Rejected Rows", rejected)

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Classified",
        result["classified_rows"],
    )

    c5.metric(
        "Needs Review",
        result["review_required_rows"],
    )

    c6.metric(
        "Acceptance Rate",
        f"{acceptance:.1f}%",
    )

    if rejected:

        st.warning(
            f"{rejected} rows were rejected during "
            "statement validation."
        )

    if result["review_required_rows"]:

        st.info(
            "Some transactions require manual review. "
            "Review them from the Transactions workspace."
        )

    st.caption(
        f"Statement ID: {result['statement_id']}"
    )


def render_upload(client, account_id):

    with st.container(border=True):

        st.subheader("Upload bank statement")

        st.caption(
            "Supported formats: CSV, XLSX and PDF. "
            "Maximum file size: 10 MB."
        )

        with st.form(
            f"statement_upload_{account_id}",
            clear_on_submit=True,
        ):

            source = st.radio(
                "Statement source",
                ["Upload file", "Synthetic demo"],
                horizontal=True,
            )

            uploaded = st.file_uploader(
                "Choose bank statement",
                type=SUPPORTED_FORMATS,
            )

            model = st.selectbox(
                "Classification model",
                list(PREDICTION_MODES),
            )

            submitted = st.form_submit_button(
                "Process Statement",
                type="primary",
                width="stretch",
            )

        if DEMO_PATH.is_file():

            st.download_button(
                "Download synthetic demo statement",
                data=DEMO_PATH.read_bytes(),
                file_name="sample_statement.csv",
                mime="text/csv",
            )

        if not submitted:
            return

        if source == "Synthetic demo":

            if not DEMO_PATH.is_file():

                st.error(
                    "Synthetic demo file is unavailable."
                )
                return

            filename = DEMO_PATH.name
            content = DEMO_PATH.read_bytes()

        else:

            if uploaded is None:

                st.warning(
                    "Select a statement file first."
                )
                return

            filename = uploaded.name
            content = uploaded.getvalue()

        if not content:

            st.warning("The statement file is empty.")
            return

        if len(content) > MAX_UPLOAD_BYTES:

            st.error(
                "Statement exceeds the 10 MB upload limit."
            )
            return

        try:

            with st.spinner(
                "Validating and classifying transactions..."
            ):

                result = client.upload_statement(
                    account_id=account_id,
                    filename=filename,
                    content=content,
                    mode=PREDICTION_MODES[model],
                )

            st.session_state[
                "statement_processing_result"
            ] = {
                "account_id": account_id,
                "result": result,
            }

            st.rerun()

        except APIError as error:

            if error.status_code == 409:

                st.warning(
                    "This statement conflicts with an "
                    "existing import. Duplicate files "
                    "cannot be imported again."
                )

                if error.request_id:
                    st.caption(
                        f"Request ID: {error.request_id}"
                    )

            else:

                handle_api_error(error)


def render_history(client, account_id):

    st.subheader("Statement history")

    try:

        statements = client.statements(account_id)

    except APIError as error:

        handle_api_error(error)
        return

    if not statements:

        st.info(
            "No statements imported for this account."
        )
        return

    rows = [
        {
            "Filename": item["filename"],
            "Format": item["file_format"],
            "Status": item["status"],
            "Total Rows": item["total_rows"],
            "Accepted": item["accepted_rows"],
            "Rejected": item["rejected_rows"],
            "Imported At": item["created_at"],
        }
        for item in statements
    ]

    st.metric(
        "Imported Statements",
        len(statements),
    )

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        width="stretch",
    )


def render_statements(client):

    st.title("Statements")

    st.caption(
        "Import bank statements and automatically "
        "classify financial transactions."
    )

    account_id = select_active_account(
        client,
        key="statements_account_selector",
    )

    if not account_id:
        return

    render_upload(client, account_id)

    saved = st.session_state.get(
        "statement_processing_result"
    )

    if saved and saved["account_id"] == account_id:

        render_processing_result(
            saved["result"]
        )

        if st.button("Dismiss processing result"):

            st.session_state.pop(
                "statement_processing_result",
                None,
            )

            st.rerun()

    st.divider()

    render_history(client, account_id)

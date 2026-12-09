"""Transaction management and classification review."""

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error
from frontend.components.account_selector import select_active_account


STATUSES = {
    "All statuses": None,
    "Classified": "CLASSIFIED",
    "Needs review": "NEEDS_REVIEW",
    "Manually reviewed": "MANUALLY_REVIEWED",
}


def render_transactions(client):

    st.title("Transactions")
    st.caption("Explore and review financial transactions.")

    account_id = select_active_account(
        client,
        key="transactions_account_selector",
    )

    if not account_id:
        return

    notice = st.session_state.get("transaction_notice")

    if notice and notice["account_id"] == account_id:
        st.success(notice["message"])
        st.session_state.pop("transaction_notice", None)

    try:
        payload = client.categories()

        categories = (
            payload.get("categories", [])
            if isinstance(payload, dict)
            else payload
        )

        if not isinstance(categories, list) or not all(
            isinstance(item, str) for item in categories
        ):
            st.error("Unexpected category API response.")
            return

        categories = [
            item for item in categories
            if item != "Unknown"
        ]

        if not categories:
            st.error("No supported categories available.")
            return

        c1, c2, c3 = st.columns(3)

        with c1:
            category = st.selectbox(
                "Category",
                ["All categories", *categories, "Unknown"],
            )

        with c2:
            status = st.selectbox(
                "Classification status",
                list(STATUSES),
            )

        with c3:
            limit = st.selectbox(
                "Rows per page",
                [10, 25, 50, 100],
                index=1,
            )

        signature = (
            account_id, category, status, limit
        )

        if st.session_state.get("txn_signature") != signature:
            st.session_state["txn_signature"] = signature
            st.session_state["txn_page"] = 0

        page = st.session_state.get("txn_page", 0)

        def fetch(number):
            return client.transactions(
                account_id=account_id,
                offset=number * limit,
                limit=limit,
                category=(
                    None if category == "All categories"
                    else category
                ),
                classification_status=STATUSES[status],
            )

        result = fetch(page)

        total = result["total"]

        pages = max(1, (total + limit - 1) // limit)

        if page >= pages:
            page = pages - 1
            st.session_state["txn_page"] = page
            result = fetch(page)

        records = result["transactions"]

        c1, c2, c3 = st.columns(3)

        c1.metric("Matching Transactions", total)
        c2.metric("Displayed Transactions", len(records))
        c3.metric("Page", f"{page + 1} / {pages}")

        if not records:
            st.info(
                "No matching transactions. Import a statement "
                "or change the filters."
            )
            return

        rows = [
            {
                "Date": item["transaction_date"],
                "Transaction": item["transaction_text"],
                "Amount (INR)": item["amount"],
                "Direction": item["transaction_type"],
                "Category": item["category"],
                "Confidence": item["confidence"],
                "Status": item["classification_status"],
            }
            for item in records
        ]

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            width="stretch",
            column_config={
                "Amount (INR)": st.column_config.NumberColumn(
                    format="%.2f"
                ),
                "Confidence": st.column_config.ProgressColumn(
                    min_value=0.0,
                    max_value=1.0,
                    format="percent",
                ),
            },
        )

        left, right = st.columns(2)

        with left:
            if st.button(
                "Previous",
                disabled=page == 0,
                width="stretch",
            ):
                st.session_state["txn_page"] = page - 1
                st.rerun()

        with right:
            if st.button(
                "Next",
                disabled=page + 1 >= pages,
                width="stretch",
            ):
                st.session_state["txn_page"] = page + 1
                st.rerun()

        st.divider()

        lookup = {
            item["id"]: item for item in records
        }

        transaction_id = st.selectbox(
            "Inspect transaction",
            list(lookup),
            format_func=lambda value: (
                f"{lookup[value]['transaction_date']} | "
                f"{lookup[value]['transaction_text'][:80]} | "
                f"{value[:8]}"
            ),
        )

        transaction = client.transaction(transaction_id)

        st.subheader("Transaction details")
        st.text(transaction["transaction_text"])

        confidence = transaction.get("confidence")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Amount",
            f"INR {transaction['amount']:,.2f}",
        )

        c2.metric(
            "Direction",
            transaction["transaction_type"],
        )

        c3.metric(
            "Original Model Confidence",
            f"{confidence:.2%}"
            if confidence is not None
            else "Unavailable",
        )

        st.write("Assigned category:", transaction["category"])
        st.write(
            "Suggested category:",
            transaction.get("suggested_category"),
        )
        st.write(
            "Classification status:",
            transaction["classification_status"],
        )
        st.write(
            "Prediction mode:",
            transaction.get("prediction_mode"),
        )
        st.write(
            "Model version:",
            transaction.get("model_version"),
        )

        for reason in transaction.get("review_reasons", []):
            st.warning(reason)

        st.divider()
        st.subheader("Manual classification review")

        preferred = transaction["category"]

        if preferred not in categories:
            preferred = transaction.get("suggested_category")

        index = (
            categories.index(preferred)
            if preferred in categories
            else 0
        )

        with st.form(
            f"review_{transaction_id}",
            clear_on_submit=True,
        ):

            corrected = st.selectbox(
                "Correct category",
                categories,
                index=index,
            )

            reason = st.text_area(
                "Review reason",
                max_chars=500,
            )

            submitted = st.form_submit_button(
                "Save Classification Review",
                type="primary",
                width="stretch",
            )

        if submitted:

            reason = reason.strip()

            if len(reason) < 3:
                st.warning(
                    "Enter a reason of at least 3 characters."
                )
            else:
                review = client.review_transaction(
                    transaction_id=transaction_id,
                    category=corrected,
                    reason=reason,
                )

                st.session_state["transaction_notice"] = {
                    "account_id": account_id,
                    "message": (
                        f"Review saved: {review['old_category']} "
                        f"to {review['new_category']}."
                    ),
                }

                st.rerun()

        st.divider()
        st.subheader("Classification review history")

        history = client.review_history(transaction_id)

        if history:
            st.dataframe(
                pd.DataFrame(history),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("No manual reviews recorded.")

    except APIError as error:
        handle_api_error(error)

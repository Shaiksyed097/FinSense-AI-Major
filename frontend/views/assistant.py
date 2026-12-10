"""Grounded financial assistant workspace."""

import time

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error
from frontend.components.account_selector import select_active_account


QUESTIONS = {
    "Financial overview":
        "Summarize my financial activity.",
    "Cash flow analysis":
        "Analyze my cash flow.",
    "Spending analysis":
        "Which categories have the highest spending?",
    "Income analysis":
        "Analyze my salary and income.",
    "Monthly trends":
        "Analyze my monthly financial trends.",
    "Anomaly analysis":
        "Are there any unusual transactions?",
    "Recurring payments":
        "Identify my recurring payments.",
    "Expense forecasting":
        "Forecast my expenses for the next 3 months.",
    "Custom question": "",
}


SOURCE_LABELS = {
    "DETERMINISTIC": "Local deterministic analysis",
    "GENAI_GROUNDED": "Grounded generative AI",
}


def readable(value):

    if value is None:
        return "Unavailable"

    return str(value).replace("_", " ").title()


def render_facts(facts):

    st.subheader("Verified supporting facts")

    if not facts:

        st.info(
            "No supporting financial facts were returned."
        )

        return

    if all(isinstance(item, dict) for item in facts):

        frame = pd.DataFrame(facts)

        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
        )

    else:

        st.json(facts)

    st.caption(
        "These facts are supplied by the backend financial "
        "context and verification pipeline."
    )


def render_traces(result):

    traces = result.get("traces", [])

    st.subheader("Model execution and routing")

    if not traces:

        st.info(
            "No external model attempts were recorded."
        )

        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Recorded Attempts",
        len(traces),
    )

    c2.metric(
        "Successful Attempts",
        sum(
            item.get("status") == "SUCCESS"
            for item in traces
        ),
    )

    c3.metric(
        "Reported Total Tokens",
        result.get("reported_total_tokens", 0),
    )

    frame = pd.DataFrame(traces)

    preferred = [
        "provider",
        "model",
        "attempt",
        "status",
        "latency_seconds",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "error",
    ]

    columns = [
        name for name in preferred
        if name in frame.columns
    ]

    if columns:

        st.dataframe(
            frame[columns],
            hide_index=True,
            width="stretch",
        )

    with st.expander("Complete execution traces"):

        st.json(traces)

    st.caption(
        "Reported provider tokens may differ from charged "
        "budget tokens. Missing provider usage is not zero usage."
    )


def render_usage(result):

    usage = result.get("daily_usage", {})
    budget = result.get("budget", {})

    st.subheader("Daily usage and budget")

    st.caption(
        "Usage is scoped to the signed-in user, "
        "not only the selected financial account."
    )

    with st.expander("Daily usage details"):

        if usage:
            st.json(usage)
        else:
            st.info("No daily usage information returned.")

    with st.expander("Token budget details"):

        if budget:

            enabled = budget.get("enabled")

            if enabled is not None:

                st.write(
                    "Budget protection:",
                    "Enabled" if enabled else "Disabled",
                )

            st.json(budget.get("user", budget))

        else:

            st.info("No budget information returned.")


def render_response(result, elapsed):

    status = result.get("status")

    if status == "INPUT_REJECTED":

        st.error(
            result.get(
                "answer",
                "The question failed input screening.",
            )
        )

        st.info(
            "Ask a financial question without sensitive "
            "identifiers or instructions to bypass safeguards."
        )

        if result.get("request_id"):

            st.caption(
                f"Request ID: {result['request_id']}"
            )

        render_usage(result)

        return

    if status != "SUCCESS":

        st.warning(
            "Assistant returned status: "
            + str(status)
        )

        with st.expander("Response details"):

            st.json(result)

        return

    source = result.get("response_source")
    provider = result.get("provider")
    model = result.get("model")
    insight = result.get("insight_type")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Response Source",
        SOURCE_LABELS.get(
            source,
            readable(source),
        ),
    )

    c2.metric(
        "External Provider",
        provider or "Not used",
    )

    c3.metric(
        "Response Time",
        f"{elapsed:.2f} s",
    )

    if model:

        st.write("**Model:**", model)

    st.write(
        "**Insight type:**",
        readable(insight),
    )

    if insight == "INSUFFICIENT_DATA":

        st.warning(
            "Available financial evidence is insufficient "
            "for this question."
        )

    elif source == "GENAI_GROUNDED":

        st.success(
            "A validated external insight plan was used."
        )

    elif source == "DETERMINISTIC":

        st.info(
            "The response was generated using "
            "local deterministic financial analysis."
        )

        if result.get("traces"):

            st.caption(
                "External attempts were recorded, "
                "but the final response used local analysis."
            )

    st.divider()

    with st.chat_message("assistant"):

        st.write(
            result.get(
                "answer",
                "No answer returned.",
            )
        )

    render_facts(
        result.get("supporting_facts", [])
    )

    actions = result.get("suggested_actions")

    if actions is None:
        actions = result.get("actions", [])

    if actions:

        st.subheader("Suggested actions")

        if isinstance(actions, list):

            for action in actions:

                if isinstance(action, str):
                    st.write("- " + action)
                else:
                    st.json(action)

        else:

            st.write(actions)

    st.divider()

    render_traces(result)

    st.divider()

    render_usage(result)

    limitations = result.get("limitations", [])

    if limitations:

        st.subheader("Interpretation and limitations")

        for item in limitations:
            st.caption("- " + item)

    if result.get("request_id"):

        st.caption(
            f"Request ID: {result['request_id']}"
        )

    with st.expander("Raw assistant API response"):

        st.json(result)


def render_assistant(client):

    st.title("AI Financial Assistant")

    st.caption(
        "Grounded financial intelligence with "
        "privacy-aware multi-model orchestration."
    )

    account_id = select_active_account(
        client,
        key="assistant_account_selector",
    )

    if not account_id:
        return

    example = st.selectbox(
        "Question template",
        list(QUESTIONS),
        key="assistant_question_template",
    )

    question = st.text_area(
        "Ask a financial question",
        value=QUESTIONS[example],
        max_chars=500,
        height=130,
        key=f"assistant_question_{account_id}_{example}",
    )

    st.caption(
        "Do not enter account numbers, card numbers, "
        "PAN, IFSC, email addresses or API keys."
    )

    st.subheader("Privacy and processing")

    allow_external = st.checkbox(
        "Allow external AI processing for this request",
        value=False,
        key=f"assistant_consent_{account_id}",
    )

    if allow_external:

        st.warning(
            "Relevant financial facts may be transmitted "
            "to a configured external AI provider. "
            "External requests may consume tokens."
        )

        st.caption(
            "The backend constructs a controlled prompt "
            "without transmitting the raw question."
        )

    else:

        st.info(
            "Local analysis mode. External LLM processing "
            "is not permitted for this request."
        )

    signature = (
        account_id,
        question.strip(),
        allow_external,
    )

    try:

        if st.button(
            "Ask Financial Assistant",
            type="primary",
            width="stretch",
        ):

            st.session_state.pop(
                "assistant_result", None
            )

            if not question.strip():

                st.warning(
                    "Enter a financial question."
                )

                return

            with st.spinner(
                "Analyzing financial evidence..."
            ):

                started = time.perf_counter()

                from frontend.components.autocorrect import autocorrect_input

                corrected_question = autocorrect_input(
                    client,
                    question.strip(),
                    mode="general",
                    allow_external=False,
                )

                result = client.assistant(
                    account_id=account_id,
                    question=corrected_question,
                    allow_external=allow_external,
                )

                elapsed = (
                    time.perf_counter() - started
                )

            st.session_state["assistant_result"] = {
                "signature": signature,
                "result": result,
                "elapsed": elapsed,
            }

        saved = st.session_state.get(
            "assistant_result"
        )

        if not saved or saved["signature"] != signature:

            st.info(
                "Submit a question to generate an answer "
                "for the selected account and processing mode."
            )

            return

        st.divider()

        with st.chat_message("user"):

            st.text(question.strip())

        render_response(
            saved["result"],
            saved["elapsed"],
        )

        st.caption(
            "This answer reflects the transaction data "
            "available when the request was submitted."
        )

    except APIError as error:

        handle_api_error(error)

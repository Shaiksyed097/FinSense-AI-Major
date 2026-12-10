"""Reusable GenAI usage and budget visualizations."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def number(value):

    if value is None:
        return "Unavailable"

    return f"{int(value):,}"


def show_chart(fig, height=350):

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=35, b=15),
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )


def render_usage_metrics(usage):

    st.subheader("Daily provider activity")

    st.caption(
        "Accounting date (UTC): "
        + str(usage.get("date_utc", "Unavailable"))
    )

    attempts = usage["attempts"]

    responses = usage.get(
        "provider_response_attempts",
        usage.get("successful_attempts", 0),
    )

    failed = usage["failed_provider_attempts"]
    unknown = usage["unknown_usage_attempts"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Provider Attempts",
        number(attempts),
    )

    c2.metric(
        "Responses Received",
        number(responses),
    )

    c3.metric(
        "Provider Failures",
        number(failed),
    )

    c4.metric(
        "Unknown Usage Attempts",
        number(unknown),
    )

    if attempts > 0:

        rate = responses / attempts

        st.progress(
            min(1.0, max(0.0, rate)),
            text=f"Provider response rate: {rate:.2%}",
        )

        other = max(
            0,
            attempts - responses - failed,
        )

        frame = pd.DataFrame({
            "Status": [
                "Response Received",
                "Provider Failed",
                "Other Recorded Status",
            ],
            "Attempts": [
                responses,
                failed,
                other,
            ],
        })

        frame = frame[frame["Attempts"] > 0]

        fig = px.pie(
            frame,
            names="Status",
            values="Attempts",
            hole=0.55,
            color="Status",
            color_discrete_map={
                "Response Received": "#426B54",
                "Provider Failed": "#B85C5C",
                "Other Recorded Status": "#87928B",
            },
        )

        show_chart(fig)

    else:

        st.info(
            "No external provider attempts have "
            "been recorded for this UTC day."
        )

    st.caption(
        "Provider responses are not necessarily "
        "validated or accepted insight plans. "
        "Retries may count as separate attempts."
    )

    st.subheader("Reported token consumption")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Input Tokens",
        number(usage["input_tokens"]),
    )

    c2.metric(
        "Output Tokens",
        number(usage["output_tokens"]),
    )

    c3.metric(
        "Reported Total Tokens",
        number(usage["total_tokens"]),
    )

    frame = pd.DataFrame({
        "Token Type": [
            "Input",
            "Output",
            "Provider-reported Total",
        ],
        "Tokens": [
            usage["input_tokens"],
            usage["output_tokens"],
            usage["total_tokens"],
        ],
    })

    fig = px.bar(
        frame,
        x="Token Type",
        y="Tokens",
        color="Token Type",
        text_auto=True,
    )

    fig.update_layout(showlegend=False)

    show_chart(fig, height=320)

    if unknown > 0:

        st.warning(
            f"{unknown:,} provider attempts have "
            "unknown total token usage. Reported "
            "token totals may therefore be incomplete."
        )

    st.caption(
        "Provider-reported totals are displayed as "
        "recorded, rather than reconstructed from "
        "input and output token counts."
    )


def render_budget_metrics(budget):

    st.subheader("Daily token budget")

    st.caption(
        "Accounting date (UTC): "
        + str(budget.get("date_utc", "Unavailable"))
    )

    limit = int(budget["limit"])
    charged = int(budget["charged_tokens"])
    remaining = int(budget["remaining_tokens"])

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Daily Token Limit",
        number(limit),
    )

    c2.metric(
        "Charged / Reserved Tokens",
        number(charged),
    )

    c3.metric(
        "Remaining Tokens",
        number(remaining),
    )

    if limit <= 0:

        st.error("Invalid daily budget limit.")

        return

    utilization = charged / limit

    st.progress(
        min(1.0, max(0.0, utilization)),
        text=f"Budget utilization: {utilization:.2%}",
    )

    color = (
        "#B85C5C"
        if utilization >= 1
        else "#A67C32"
        if utilization >= 0.8
        else "#496A80"
    )

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=utilization * 100,
            number={
                "suffix": "%",
                "valueformat": ".2f",
            },
            title={
                "text": "Daily Budget Utilization",
            },
            gauge={
                "axis": {
                    "range": [
                        0,
                        max(100, utilization * 100),
                    ],
                },
                "bar": {
                    "color": color,
                },
                "steps": [
                    {
                        "range": [0, 80],
                        "color": "#E5EEE8",
                    },
                    {
                        "range": [80, 100],
                        "color": "#F3EBDD",
                    },
                ],
                "threshold": {
                    "value": 100,
                    "line": {
                        "color": "#B85C5C",
                        "width": 4,
                    },
                },
            },
        )
    )

    show_chart(fig, height=300)

    if charged > limit:

        st.error(
            "Recorded charges exceed the daily limit. "
            "Actual provider usage can exceed "
            "the original reservation."
        )

    elif remaining == 0:

        st.warning(
            "No remaining tokens in this daily allowance."
        )

    elif utilization >= 0.8:

        st.warning(
            "At least 80% of the daily allowance "
            "has been allocated."
        )

    else:

        st.info(
            "The ledger reports remaining token allowance."
        )

    st.caption(
        "Charged tokens include active reservations, "
        "settled provider usage and conservative charges "
        "when actual usage is unknown."
    )

    st.caption(
        "Remaining personal allowance does not guarantee "
        "that the application-wide budget has capacity."
    )


def render_accounting_notes():

    with st.expander("How token accounting works"):

        st.markdown(
            """
- External provider attempts are recorded individually.
- Budget reservations are made before provider execution
  when budget protection is enabled.
- Reservations are reconciled with actual reported usage.
- Unknown usage retains the conservative reservation charge.
- Usage and budget summaries follow UTC calendar days.
- Local deterministic analysis does not require an
  external LLM request.
- Token counts are not monetary billing amounts.
- Provider response success does not establish
  successful financial fact verification.
            """
        )

        st.caption(
            "The summary endpoints do not expose "
            "provider-wise aggregates, distinct request counts, "
            "reservation breakdowns or the enforcement toggle."
        )

"""Account-scoped financial intelligence workspace."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import APIError
from frontend.components.session import handle_api_error
from frontend.components.account_selector import select_active_account


MODEL_NAMES = {
    "moving_average_3": "3-Month Moving Average",
    "linear_trend": "Linear Regression Trend",
    "seasonal_naive": "Seasonal Naive",
}


def money(value):

    if value is None:
        return "Unavailable"

    return f"₹{float(value):,.2f}"


def percentage(value):

    if value is None:
        return "Unavailable"

    return f"{float(value):.2f}%"


def show_chart(fig, height=380):

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=35, b=15),
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )


def show_limitations(result):

    limitations = result.get("limitations", [])

    if limitations:

        st.subheader("Interpretation and limitations")

        for item in limitations:
            st.caption("- " + item)


def render_summary(result):

    if result.get("status") != "SUCCESS":

        st.info(
            "No transactions available for the selected period."
        )

        return

    summary = result["summary"]

    st.subheader("Financial overview")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Credits",
        money(summary["total_credit"]),
    )

    c2.metric(
        "Total Debits",
        money(summary["total_debit"]),
    )

    c3.metric(
        "Net Cash Flow",
        money(summary["net_cash_flow"]),
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Salary and Income",
        money(summary["salary_and_income"]),
    )

    c5.metric(
        "Cash Flow Surplus Rate",
        percentage(summary["cash_flow_surplus_rate"]),
    )

    c6.metric(
        "Transactions",
        result["transaction_count"],
    )

    review_count = result.get(
        "review_required_count", 0
    )

    if review_count:

        review_label = (
            "transaction requires"
            if review_count == 1
            else "transactions require"
        )

        st.warning(
            f"{review_count} {review_label} classification "
            "review. Category-level totals may change after review."
        )

    st.caption(
        "Credits include all incoming transactions. "
        "Debits include transfers, investments and other "
        "outflows, not only consumption expenses."
    )

    st.divider()

    st.subheader("Monthly cash flow")

    monthly = pd.DataFrame(
        summary.get("monthly_cash_flow", [])
    )

    if not monthly.empty:

        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=monthly["month"],
            y=monthly["credit"],
            name="Credits",
            marker_color="#426B54",
        ))

        fig.add_trace(go.Bar(
            x=monthly["month"],
            y=monthly["debit"],
            name="Debits",
            marker_color="#B85C5C",
        ))

        fig.add_trace(go.Scatter(
            x=monthly["month"],
            y=monthly["net_cash_flow"],
            name="Net cash flow",
            mode="lines+markers",
            line=dict(color="#496A80", width=3),
        ))

        fig.update_layout(
            barmode="group",
            bargap=0.35,
            bargroupgap=0.12,
            yaxis_title="Amount (INR)",
            xaxis_title="Month",
        )

        fig.update_xaxes(
            type="category",
            categoryorder="category ascending",
        )

        show_chart(fig)

        with st.expander("Monthly financial records"):

            st.dataframe(
                monthly,
                hide_index=True,
                width="stretch",
            )

    st.divider()

    st.subheader("Category-wise debit distribution")

    categories = pd.DataFrame(
        summary.get("category_debits", [])
    )

    if categories.empty:

        st.info("No debit transactions available.")

        return

    left, right = st.columns(2)

    with left:

        fig = px.pie(
            categories,
            names="category",
            values="amount",
            hole=0.55,
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent",
        )

        show_chart(fig, height=420)

    with right:

        fig = px.bar(
            categories,
            x="amount",
            y="category",
            orientation="h",
            color_discrete_sequence=["#496A80"],
        )

        fig.update_yaxes(
            autorange="reversed",
            title=None,
        )

        fig.update_xaxes(
            title="Debit amount (INR)"
        )

        show_chart(
            fig,
            height=max(420, len(categories) * 28),
        )

    st.dataframe(
        categories.rename(columns={
            "category": "Category",
            "amount": "Amount (INR)",
            "percentage": "Share (%)",
        }),
        hide_index=True,
        width="stretch",
    )


def render_anomalies(result):

    st.subheader("Financial anomaly detection")

    st.caption(
        "Account-specific Isolation Forest and "
        "transaction-level anomaly rules."
    )

    if result.get("status") != "SUCCESS":

        st.warning(
            "Insufficient historical data for anomaly detection."
        )

        if "historical_debit_count" in result:

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Historical Debits",
                result["historical_debit_count"],
            )

            c2.metric(
                "Recent Debits",
                result["recent_debit_count"],
            )

            c3.metric(
                "Required Historical Debits",
                result["minimum_historical_debits"],
            )

        if result.get("reason"):
            st.info(result["reason"])

        st.caption(
            "At least 50 historical debits and recent "
            "debit transactions are required."
        )

        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Historical Debits",
        result["historical_debit_count"],
    )

    c2.metric(
        "Evaluated Transactions",
        result["evaluated_transactions"],
    )

    c3.metric(
        "Flagged Transactions",
        result["flagged_count"],
    )

    st.write(
        "Recent analysis begins:",
        result["cutoff_date"],
    )

    st.warning(
        "Anomaly flags are review recommendations, "
        "not confirmed fraud."
    )

    flagged = result.get("flagged_transactions", [])

    if not flagged:

        st.success(
            "No transactions were flagged by the current detector."
        )

    else:

        frame = pd.DataFrame(flagged)

        frame["reasons"] = frame["reasons"].apply(
            lambda items: ", ".join(items)
        )

        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
        )

        fig = px.scatter(
            frame,
            x="amount",
            y="anomaly_score",
            color="category",
            hover_data=[
                "merchant",
                "reasons",
                "amount_to_category_median",
            ],
            labels={
                "amount": "Amount (INR)",
                "anomaly_score": "Isolation Forest anomaly score",
            },
        )

        show_chart(fig)

        st.caption(
            "Transactions may also be flagged by amount "
            "or merchant rules, independently of the model score."
        )

    show_limitations(result)


def render_recurring(result):

    st.subheader("Recurring financial patterns")

    if result.get("status") != "SUCCESS":

        st.warning(
            "Insufficient history to identify recurring patterns."
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Observed Months",
            result.get("observed_months", 0),
        )

        c2.metric(
            "Minimum Months",
            result.get("minimum_months", 3),
        )

        st.caption(
            "Recurring analysis requires identifiable merchants "
            "and sufficient historical payment observations."
        )

        return

    patterns = result.get("patterns", [])

    debits = [
        item for item in patterns
        if item["transaction_type"] == "DEBIT"
    ]

    credits = [
        item for item in patterns
        if item["transaction_type"] == "CREDIT"
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Detected Patterns",
        result["pattern_count"],
    )

    c2.metric(
        "Typical Monthly Recurring Debits",
        money(sum(
            item["typical_amount"] for item in debits
        )),
    )

    c3.metric(
        "Typical Monthly Recurring Credits",
        money(sum(
            item["typical_amount"] for item in credits
        )),
    )

    st.write(
        "Observed months:",
        result["observed_months"],
    )

    if not patterns:

        st.info(
            "No qualifying recurring patterns were detected."
        )

    else:

        frame = pd.DataFrame(patterns)

        fig = px.bar(
            frame,
            x="typical_amount",
            y="merchant",
            color="transaction_type",
            orientation="h",
            barmode="group",
            hover_data=["category", "payment_type"],
            color_discrete_map={
                "DEBIT": "#B85C5C",
                "CREDIT": "#426B54",
            },
        )

        fig.update_yaxes(
            autorange="reversed",
            title=None,
        )

        fig.update_xaxes(
            title="Typical monthly amount (INR)"
        )

        show_chart(
            fig,
            height=max(350, len(patterns) * 32),
        )

        display = frame.drop(
            columns=["transaction_ids"],
            errors="ignore",
        )

        st.dataframe(
            display,
            hide_index=True,
            width="stretch",
            column_config={
                "regularity_score":
                    st.column_config.ProgressColumn(
                        min_value=0.0,
                        max_value=1.0,
                        format="percent",
                    ),
                "typical_amount":
                    st.column_config.NumberColumn(
                        format="%.2f"
                    ),
            },
        )

    show_limitations(result)


def render_forecast(result):

    st.subheader("Monthly debit forecasting")

    status = result.get("status")

    if status == "MISSING_MONTHS":

        st.warning(
            result.get(
                "message",
                "Continuous monthly history required.",
            )
        )

        return

    if status != "FORECAST_AVAILABLE":

        st.warning(
            "Insufficient historical data for forecasting."
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Available Months",
            result.get(
                "available_months",
                result.get("historical_months", 0),
            ),
        )

        c2.metric(
            "Required Months",
            result.get("required_months", 18),
        )

        st.caption(
            "At least 18 continuous months of debit "
            "history are required."
        )

        return

    selected = result["selected_model"]

    forecasts = result.get("forecast", [])

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Selected Model",
        MODEL_NAMES.get(selected, selected),
    )

    c2.metric(
        "Historical Months",
        result["historical_months"],
    )

    c3.metric(
        "Holdout MAE",
        money(result["holdout_mae"]),
    )

    st.caption(
        f"Chronological holdout evaluation: "
        f"{result['holdout_months']} months."
    )

    if forecasts:

        frame = pd.DataFrame(forecasts)

        c1, c2 = st.columns(2)

        c1.metric(
            "Next Month Estimated Debits",
            money(frame.iloc[0]["predicted_debits"]),
        )

        c2.metric(
            "Total Forecasted Debits",
            money(frame["predicted_debits"].sum()),
        )

        fig = px.line(
            frame,
            x="month",
            y="predicted_debits",
            markers=True,
            color_discrete_sequence=["#496A80"],
            labels={
                "month": "Forecast month",
                "predicted_debits": "Estimated debits (INR)",
            },
        )

        fig.update_traces(
            line=dict(dash="dash", width=3)
        )

        show_chart(fig)

        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
        )

    st.divider()

    st.subheader("Forecast model evaluation")

    metrics = result.get("validation_metrics", {})

    if metrics:

        rows = [
            {
                "Model": MODEL_NAMES.get(name, name),
                "Validation MAE": values["validation_mae"],
                "Validation Months": values["validation_months"],
                "Selected": name == selected,
            }
            for name, values in metrics.items()
        ]

        frame = pd.DataFrame(rows).sort_values(
            "Validation MAE"
        )

        fig = px.bar(
            frame,
            x="Validation MAE",
            y="Model",
            color="Selected",
            orientation="h",
        )

        fig.update_yaxes(
            autorange="reversed"
        )

        show_chart(fig, height=300)

        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
        )

    st.info(
        "MAE measures historical average absolute forecast error. "
        "Lower MAE is better. It is not a prediction interval "
        "or a guarantee of future accuracy."
    )

    show_limitations(result)


def render_analytics(client):

    st.title("Financial Analytics")

    st.caption(
        "Cash flow, spending intelligence, anomaly detection, "
        "recurring payments and debit forecasting."
    )

    account_id = select_active_account(
        client,
        key="analytics_account_selector",
    )

    if not account_id:
        return

    operation = st.radio(
        "Analytics workspace",
        [
            "Financial Summary",
            "Anomaly Detection",
            "Recurring Payments",
            "Expense Forecasting",
        ],
        horizontal=True,
    )

    start_date = None
    end_date = None
    recent_months = None
    horizon = None

    if operation == "Financial Summary":

        c1, c2 = st.columns(2)

        with c1:

            start_date = st.date_input(
                "Start date (optional)",
                value=None,
            )

        with c2:

            end_date = st.date_input(
                "End date (optional)",
                value=None,
            )

        st.caption(
            "Leave both dates empty to analyze all transactions."
        )

        if (
            start_date is not None
            and end_date is not None
            and start_date > end_date
        ):

            st.error(
                "Start date must precede end date."
            )

            return

    elif operation == "Anomaly Detection":

        recent_months = st.slider(
            "Recent analysis window (months)",
            min_value=1,
            max_value=6,
            value=3,
        )

        st.caption(
            "The recent window is relative to the latest "
            "transaction month in this account."
        )

    elif operation == "Expense Forecasting":

        horizon = st.slider(
            "Forecast horizon (months)",
            min_value=1,
            max_value=12,
            value=3,
        )

        st.caption(
            "Forecasts estimate total future monthly debits."
        )

    else:

        st.caption(
            "Detect qualifying monthly credit and debit patterns."
        )

    signature = (
        account_id,
        operation,
        start_date,
        end_date,
        recent_months,
        horizon,
    )

    try:

        if st.button(
            "Run Financial Analysis",
            type="primary",
            width="stretch",
        ):

            st.session_state.pop(
                "analytics_result", None
            )

            with st.spinner(
                "Analyzing financial transactions..."
            ):

                if operation == "Financial Summary":

                    result = client.summary(
                        account_id,
                        start_date=start_date,
                        end_date=end_date,
                    )

                elif operation == "Anomaly Detection":

                    result = client.anomalies(
                        account_id,
                        recent_months=recent_months,
                    )

                elif operation == "Recurring Payments":

                    result = client.recurring(
                        account_id
                    )

                else:

                    result = client.forecast(
                        account_id,
                        horizon=horizon,
                    )

            st.session_state["analytics_result"] = {
                "signature": signature,
                "result": result,
            }

        saved = st.session_state.get(
            "analytics_result"
        )

        if not saved or saved["signature"] != signature:

            st.info(
                "Run financial analysis to display results "
                "for the selected account and settings."
            )

            return

        result = saved["result"]

        st.divider()

        st.caption(
            "Results reflect the last analysis run. "
            "Run again after importing or reviewing transactions."
        )

        if operation == "Financial Summary":

            render_summary(result)

        elif operation == "Anomaly Detection":

            render_anomalies(result)

        elif operation == "Recurring Payments":

            render_recurring(result)

        else:

            render_forecast(result)

        with st.expander("Raw analytics API response"):

            st.json(result)

    except APIError as error:

        handle_api_error(error)

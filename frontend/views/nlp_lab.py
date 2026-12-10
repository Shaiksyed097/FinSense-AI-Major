"""Interactive NLP inference and explainability laboratory."""

import time

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.api_client import APIError
from frontend.config import PREDICTION_MODES
from frontend.components.session import handle_api_error


EXAMPLES = {
    "Food and dining":
        "UPI payment to SWIGGY for food order Rs 450",
    "Salary":
        "NEFT CR MONTHLY SALARY",
    "Investment":
        "UPI ZERODHA INVESTMENT",
    "Healthcare":
        "APOLLO HOSPITAL PAYMENT",
    "Loan repayment":
        "BAJAJ FINANCE EMI PAYMENT",
    "Ambiguous transaction":
        "UPI PAYMENT",
    "Custom input": "",
}


def confidence_text(value):

    if value is None:
        return "Unavailable"

    return f"{float(value):.2%}"


def render_preprocessing(result):

    st.subheader("NLP preprocessing result")

    st.write("**Original text**")
    st.text(result.get("original_text", ""))

    st.write("**Normalized text**")
    st.code(
        result.get("normalized_text") or "(empty)",
        language=None,
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Word Count",
        result.get("word_count", 0),
    )

    c2.metric(
        "Character Count",
        result.get("character_count", 0),
    )

    c3.metric(
        "NLP Version",
        result.get("nlp_version", "Unknown"),
    )

    st.write("**Normalized tokens**")

    tokens = result.get("tokens", [])

    if tokens:
        st.code(" | ".join(tokens), language=None)
    else:
        st.info("No normalized tokens available.")

    c1, c2 = st.columns(2)

    with c1:

        st.write("**Payment mode**")

        st.write(
            result.get("detected_payment_mode")
            or "Not detected"
        )

        st.write("**Direction**")

        st.write(
            result.get("detected_direction")
            or "Not detected"
        )

    with c2:

        st.write("**Merchant matches**")

        merchants = result.get("merchant_matches")

        if merchants:
            st.write(merchants)
        else:
            st.caption("No merchant detected.")

    if result.get("requires_review"):
        st.warning("Preprocessing requires review.")

    with st.expander("Raw NLP response"):
        st.json(result)


def render_top_predictions(predictions):

    if not predictions:
        return

    frame = pd.DataFrame(predictions)

    fig = px.bar(
        frame,
        x="confidence",
        y="category",
        orientation="h",
        text="confidence",
        color_discrete_sequence=["#496A80"],
    )

    fig.update_traces(
        texttemplate="%{x:.2%}",
        textposition="auto",
    )

    fig.update_xaxes(
        range=[0, 1],
        tickformat=".0%",
        title="Model confidence",
    )

    fig.update_yaxes(
        autorange="reversed",
        title=None,
    )

    fig.update_layout(
        template="plotly_white",
        height=270,
        margin=dict(l=10, r=10, t=20, b=10),
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )


def render_prediction(result, elapsed):

    st.subheader("Classification result")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Assigned Category",
        result.get("category", "Unknown"),
    )

    c2.metric(
        "Model Confidence",
        confidence_text(result.get("confidence")),
    )

    c3.metric(
        "API Response Time",
        f"{elapsed:.2f} s",
    )

    confidence = result.get("confidence")

    if confidence is not None:

        st.progress(
            max(0.0, min(1.0, float(confidence))),
            text="Selected model confidence",
        )

    status = result.get("status")

    if status == "NEEDS_REVIEW":

        st.warning(
            "Manual review required. "
            "The suggested category is not a final classification."
        )

    elif status == "CLASSIFIED":

        st.success("Transaction classified successfully.")

    else:

        st.info(status or "Status unavailable")

    st.write(
        "Suggested category:",
        result.get("suggested_category")
        or "Unavailable",
    )

    st.write(
        "Primary model:",
        result.get("primary_model")
        or "Unavailable",
    )

    st.write(
        "Model version:",
        result.get("model_version")
        or "Unavailable",
    )

    reasons = result.get("review_reasons", [])

    if reasons:

        st.write("**Review reasons**")

        for reason in reasons:
            st.warning(reason)

    predictions = result.get("top_3", [])

    if predictions:

        st.subheader("Top three model predictions")

        render_top_predictions(predictions)

    models = result.get("model_predictions", {})

    if "svm" in models and "distilbert" in models:

        st.subheader("Hybrid verification")

        svm = models["svm"]
        transformer = models["distilbert"]

        c1, c2 = st.columns(2)

        c1.metric(
            "Linear SVM",
            svm["category"],
        )

        c1.caption(
            confidence_text(svm["confidence"])
        )

        c2.metric(
            "DistilBERT",
            transformer["category"],
        )

        c2.caption(
            confidence_text(transformer["confidence"])
        )

        if svm["category"] == transformer["category"]:

            st.success(
                "Both models agree on the suggested category."
            )

        else:

            st.warning(
                "Model disagreement detected."
            )

        st.caption(
            "Agreement alone does not guarantee classification. "
            "Confidence and context policies also apply."
        )

    st.caption(
        "Confidence is a model score, not measured accuracy "
        "or a guarantee of correctness."
    )

    with st.expander("Raw prediction response"):
        st.json(result)


def render_explanation(result):

    st.subheader("Linear SVM explanation")

    if result.get("status") != "EXPLANATION_AVAILABLE":

        st.warning(
            "Explanation unavailable: "
            + str(result.get("status", "Unknown status"))
        )

        return

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Predicted Category",
        result["predicted_category"],
    )

    c2.metric(
        "Strongest Alternative",
        result["alternative_category"],
    )

    c3.metric(
        "Model Confidence",
        confidence_text(result["confidence"]),
    )

    st.caption(
        "Pairwise calibrated linear log-odds explanation."
    )

    st.code(
        result.get("normalized_text", ""),
        language=None,
    )

    features = result.get("features", [])

    if features:

        frame = pd.DataFrame(features)

        fig = px.bar(
            frame,
            x="contribution",
            y="feature",
            color="effect",
            orientation="h",
            color_discrete_map={
                "SUPPORTS_PREDICTION": "#496A80",
                "SUPPORTS_ALTERNATIVE": "#B85C5C",
            },
        )

        fig.update_yaxes(
            autorange="reversed",
            title=None,
        )

        fig.update_xaxes(
            title="Contribution to pairwise log-odds"
        )

        fig.add_vline(
            x=0,
            line_color="#87928B",
        )

        fig.update_layout(
            template="plotly_white",
            height=max(320, len(features) * 30 + 100),
            legend_title_text="Feature effect",
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
        )

    else:

        st.info("No active feature contributions available.")

    st.subheader("Explanation fidelity")

    c1, c2 = st.columns(2)

    c1.metric(
        "Active Features",
        result["active_feature_count"],
    )

    c2.metric(
        "Reconstruction Error",
        f"{result['reconstruction_error']:.3e}",
    )

    c3, c4 = st.columns(2)

    c3.metric(
        "Actual Margin",
        f"{result['actual_margin']:.6f}",
    )

    c4.metric(
        "Reconstructed Margin",
        f"{result['reconstructed_margin']:.6f}",
    )

    st.caption(
        "Margin reconstruction uses all active features, "
        "not only the displayed top features."
    )

    st.subheader("Explanation limitations")

    for limitation in result.get("limitations", []):
        st.caption("- " + limitation)

    with st.expander("Raw explanation response"):
        st.json(result)


def render_comparison(results):

    st.subheader("Prediction mode comparison")

    rows = []

    for label, result, elapsed in results:

        rows.append({
            "Mode": label,
            "Assigned Category": result.get("category"),
            "Suggested Category": result.get("suggested_category"),
            "Confidence": result.get("confidence"),
            "Status": result.get("status"),
            "Response Time (s)": elapsed,
        })

    frame = pd.DataFrame(rows)

    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        column_config={
            "Confidence": st.column_config.ProgressColumn(
                min_value=0.0,
                max_value=1.0,
                format="percent",
            ),
            "Response Time (s)": st.column_config.NumberColumn(
                format="%.3f"
            ),
        },
    )

    valid = frame.dropna(subset=["Confidence"])

    if not valid.empty:

        fig = px.bar(
            valid,
            x="Mode",
            y="Confidence",
            color="Mode",
            text="Confidence",
        )

        fig.update_traces(
            texttemplate="%{y:.2%}",
        )

        fig.update_yaxes(
            range=[0, 1],
            tickformat=".0%",
        )

        fig.update_layout(
            template="plotly_white",
            showlegend=False,
            height=350,
        )

        st.plotly_chart(
            fig,
            width="stretch",
        )

    st.info(
        "This comparison measures predictions for one input. "
        "It is not an accuracy benchmark. Response times may "
        "differ because of model loading and runtime conditions."
    )

    for label, result, elapsed in results:

        with st.expander(label + " response"):

            st.json(result)



def render_context_enhancements(nlp):

    return


def render_nlp_lab(client):

    st.title("NLP Lab")

    st.caption(
        "Transaction classification, NLP preprocessing "
        "and explainable machine learning."
    )

    try:

        metadata = client.models()

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Primary Model",
            metadata.get("primary_model", "Linear SVM"),
        )

        c2.metric(
            "Secondary Model",
            metadata.get("secondary_model", "DistilBERT"),
        )

        c3.metric(
            "Supported Categories",
            metadata.get("num_categories", 0),
        )

        st.divider()

        example = st.selectbox(
            "Example transaction",
            list(EXAMPLES),
        )

        text = st.text_area(
            "Transaction narration",
            value=EXAMPLES[example],
            max_chars=2000,
            height=120,
            key=f"nlp_text_{example}",
        )

        payment_note = st.text_area(
            "Payment note (optional)",
            max_chars=500,
            height=100,
            placeholder="Example: Swiggy food delivery",
            help=(
                "Enter the purpose of the payment. "
                "Spelling corrections are applied automatically "
                "during NLP analysis."
            ),
            key=f"nlp_note_{example}",
        )

        operation = st.radio(
            "NLP operation",
            [
                "Live Prediction",
                "Preprocessing",
                "Explainable AI",
                "Model Comparison",
            ],
            horizontal=True,
        )

        mode = None
        top_k = None

        if operation == "Live Prediction":

            label = st.selectbox(
                "Classification model",
                list(PREDICTION_MODES),
            )

            mode = PREDICTION_MODES[label]

        elif operation == "Explainable AI":

            st.info(
                "Explanations apply to calibrated Linear SVM "
                "scores, not DistilBERT or the final review policy."
            )

            top_k = st.slider(
                "Number of features",
                min_value=1,
                max_value=30,
                value=10,
            )

        elif operation == "Model Comparison":

            st.caption(
                "Runs all three prediction modes sequentially. "
                "Transformer inference may take longer."
            )

        allow_spelling_ai = st.checkbox(
            "Enable contextual AI spelling correction",
            value=False,
            help=(
                "With your consent, the entered text is sent "
                "to Groq for contextual spelling correction. "
                "Do not enable this for confidential information."
            ),
            key="nlp_spelling_consent",
        )

        signature = (
            text,
            payment_note,
            operation,
            mode,
            top_k,
            allow_spelling_ai,
        )

        if st.button(
            "Run Analysis",
            type="primary",
            width="stretch",
        ):

            st.session_state.pop(
                "nlp_lab_result", None
            )

            if not text.strip():

                st.warning(
                    "Enter a transaction narration."
                )
                return

            with st.spinner(
                "Running NLP analysis..."
            ):

                from frontend.components.autocorrect import autocorrect_input

                original_text = text
                original_note = payment_note

                if allow_spelling_ai:

                    if len(text) <= 500:

                        text = autocorrect_input(
                            client,
                            text,
                            mode="financial",
                            allow_external=True,
                        )

                    else:

                        st.warning(
                            "External spelling correction supports "
                            "up to 500 characters. Original text retained."
                        )

                    if payment_note:

                        payment_note = autocorrect_input(
                            client,
                            payment_note,
                            mode="financial",
                            allow_external=True,
                        )

                with st.expander("Input submitted for analysis"):

                    st.write("Original narration:", original_text)
                    st.write("Processed narration:", text)

                    if original_note:
                        st.write("Original note:", original_note)
                        st.write("Processed note:", payment_note)

                if operation == "Live Prediction":

                    started = time.perf_counter()

                    result = client.predict(
                        text,
                        mode=mode,
                        payment_note=payment_note,
                    )

                    data = (
                        result,
                        time.perf_counter() - started,
                    )

                elif operation == "Preprocessing":

                    data = client.preprocess(
                        text,
                        payment_note=payment_note,
                    )

                elif operation == "Explainable AI":

                    data = client.explain(
                        text,
                        top_k=top_k,
                        payment_note=payment_note,
                    )

                else:

                    data = []

                    for label, model in PREDICTION_MODES.items():

                        started = time.perf_counter()

                        result = client.predict(
                            text,
                            mode=model,
                            payment_note=payment_note,
                        )

                        data.append((
                            label,
                            result,
                            time.perf_counter() - started,
                        ))

            st.session_state["nlp_lab_result"] = {
                "signature": signature,
                "data": data,
            }

        saved = st.session_state.get("nlp_lab_result")

        if not saved or saved["signature"] != signature:

            st.info(
                "Run analysis to display results for "
                "the current input and settings."
            )

            return

        st.divider()

        data = saved["data"]

        if operation == "Live Prediction":
            nlp_details = data[0].get("nlp", {})

        elif operation == "Preprocessing":
            nlp_details = data

        elif operation == "Explainable AI":
            nlp_details = data.get("nlp", {})

        else:
            nlp_details = (
                data[0][1].get("nlp", {})
                if data else {}
            )

        render_context_enhancements(nlp_details)

        if operation == "Live Prediction":

            result, elapsed = data

            render_prediction(result, elapsed)

            if result.get("nlp"):

                with st.expander("NLP preprocessing details"):

                    render_preprocessing(result["nlp"])

        elif operation == "Preprocessing":

            render_preprocessing(data)

        elif operation == "Explainable AI":

            render_explanation(data)

        else:

            render_comparison(data)

    except APIError as error:

        handle_api_error(error)

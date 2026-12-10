"""Static model evaluation and confidence policy dashboard."""

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from frontend.config import ROOT
from frontend.api_client import APIError
from frontend.components.session import handle_api_error


REPORTS = ROOT / "docs" / "model_evaluation"

ARTIFACTS = ROOT / "backend" / "artifacts" / "v2"

MODELS = {
    "linear_svm": "Linear SVM",
    "distilbert": "DistilBERT",
    "logistic_regression": "Logistic Regression",
    "naive_bayes": "Naive Bayes",
    "random_forest": "Random Forest",
}

SPLITS = {
    "validation": "Validation",
    "test": "Standard Test",
    "unseen_merchant_test": "Unseen Merchant Test",
}

METRICS = {
    "accuracy": "Accuracy",
    "macro_precision": "Macro Precision",
    "macro_recall": "Macro Recall",
    "macro_f1": "Macro F1",
    "weighted_f1": "Weighted F1",
}


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def percent(value):

    return f"{float(value) * 100:.2f}%"


def show_chart(fig, height=420):

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=35, b=15),
    )

    st.plotly_chart(
        fig,
        width="stretch",
    )


def show_limitations(report):

    for item in report.get("limitations", []):

        st.caption("- " + item)


def load_evaluation():

    classical = read_json(
        REPORTS / "classical_metrics.json"
    )

    transformer = read_json(
        REPORTS / "distilbert_metrics.json"
    )

    results = dict(classical["results"])

    results["distilbert"] = {
        **transformer["results"],
        "training_seconds": transformer[
            "training_metadata"
        ]["training_seconds"],
    }

    return classical, transformer, results


def render_overview(classical, transformer, results):

    st.subheader("Evaluation dataset")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Training Records",
        f"{classical['training_records']:,}",
    )

    c2.metric(
        "Validation Records",
        f"{classical['validation_records']:,}",
    )

    c3.metric(
        "Test Records",
        f"{results['linear_svm']['test']['records']:,}",
    )

    c4.metric(
        "Unseen Merchant Records",
        f"{results['linear_svm']['unseen_merchant_test']['records']:,}",
    )

    st.caption(
        f"Model version: {classical['model_version']} | "
        f"Categories: {len(classical['categories'])} | "
        f"Random seed: {classical['random_seed']}"
    )

    selected = classical["selected_model"]

    st.info(
        "Selected classical model: "
        + MODELS.get(selected, selected)
        + " | Selection metric: "
        + classical["selection_metric"]
    )

    st.subheader("Model performance comparison")

    split = st.selectbox(
        "Evaluation split",
        list(SPLITS),
        index=1,
        format_func=SPLITS.get,
        key="evaluation_overview_split",
    )

    rows = []

    for name, model in results.items():

        metrics = model[split]

        rows.append({
            "Model": MODELS.get(name, name),
            **{
                label: metrics[key] * 100
                for key, label in METRICS.items()
            },
            "Records": metrics["records"],
            "Inference (ms/record)":
                metrics["milliseconds_per_record"],
            "Training (seconds)":
                model.get("training_seconds"),
            "Artifact Size (MB)":
                model.get("artifact_size_mb"),
        })

    frame = pd.DataFrame(rows).sort_values(
        "Macro F1",
        ascending=False,
    )

    metric = st.selectbox(
        "Comparison metric",
        list(METRICS.values()),
        key="evaluation_comparison_metric",
    )

    fig = px.bar(
        frame.sort_values(metric, ascending=False),
        x="Model",
        y=metric,
        color="Model",
        text_auto=".2f",
    )

    fig.update_yaxes(
        range=[0, 105],
        title=f"{metric} (%)",
    )

    fig.update_layout(showlegend=False)

    show_chart(fig)

    st.dataframe(
        frame.round(4),
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Classification metrics are percentages. "
        "Inference timing measures saved batch throughput, "
        "not individual API response latency. "
        "Unavailable artifact sizes are left blank."
    )

    st.subheader("Generalization to unseen merchants")

    comparison = []

    for name, model in results.items():

        for split in ["test", "unseen_merchant_test"]:

            comparison.append({
                "Model": MODELS.get(name, name),
                "Split": SPLITS[split],
                "Accuracy (%)":
                    model[split]["accuracy"] * 100,
            })

    fig = px.bar(
        pd.DataFrame(comparison),
        x="Model",
        y="Accuracy (%)",
        color="Split",
        barmode="group",
        text_auto=".2f",
    )

    fig.update_yaxes(range=[0, 105])

    show_chart(fig)

    st.subheader("Evaluation limitations")

    st.caption(
        "These are synthetic benchmarks. "
        "Unseen merchants may share contextual patterns "
        "with training data. Real-world generalization "
        "has not been established by these reports."
    )

    st.caption(
        "The original benchmark reports predate "
        "the separate confidence calibration stage."
    )


def render_classification(results, categories):

    st.subheader("Detailed classification performance")

    c1, c2 = st.columns(2)

    with c1:

        model = st.selectbox(
            "Model",
            list(MODELS),
            format_func=MODELS.get,
            key="evaluation_detail_model",
        )

    with c2:

        split = st.selectbox(
            "Dataset",
            list(SPLITS),
            index=1,
            format_func=SPLITS.get,
            key="evaluation_detail_split",
        )

    metrics = results[model][split]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Accuracy",
        percent(metrics["accuracy"]),
    )

    c2.metric(
        "Macro Precision",
        percent(metrics["macro_precision"]),
    )

    c3.metric(
        "Macro Recall",
        percent(metrics["macro_recall"]),
    )

    c4.metric(
        "Macro F1",
        percent(metrics["macro_f1"]),
    )

    prefix = f"{model}_{split}"

    report = read_json(
        REPORTS / f"{prefix}_classification_report.json"
    )

    st.subheader("Category-level performance")

    rows = []

    for category in categories:

        values = report.get(category)

        if not isinstance(values, dict):
            continue

        rows.append({
            "Category": category,
            "Precision": values["precision"] * 100,
            "Recall": values["recall"] * 100,
            "F1": values["f1-score"] * 100,
            "Support": int(values["support"]),
        })

    frame = pd.DataFrame(rows)

    if not frame.empty:

        chart_metric = st.selectbox(
            "Category metric",
            ["F1", "Precision", "Recall"],
        )

        fig = px.bar(
            frame.sort_values(chart_metric),
            x=chart_metric,
            y="Category",
            orientation="h",
            color=chart_metric,
            color_continuous_scale="Blues",
            hover_data=["Support"],
        )

        fig.update_xaxes(
            range=[0, 105],
            title=f"{chart_metric} (%)",
        )

        show_chart(fig, height=650)

        st.dataframe(
            frame.round(2),
            hide_index=True,
            width="stretch",
        )

    st.subheader("Confusion matrix")

    matrix = REPORTS / f"{prefix}_confusion_matrix.png"

    if matrix.is_file():

        st.image(
            str(matrix),
            width="stretch",
        )

    else:

        st.warning(
            "Saved confusion matrix is unavailable."
        )

    with st.expander("Complete classification report"):

        st.json(report)


def render_calibration():

    report = read_json(
        REPORTS / "calibration_report.json"
    )

    st.subheader("Confidence calibration")

    st.caption(
        "Calibration source: "
        + report["calibration_source"]
    )

    svm = report["svm"]
    transformer = report["distilbert"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "SVM Confidence Threshold",
        percent(svm["policy"]["threshold"]),
    )

    c2.metric(
        "DistilBERT Confidence Threshold",
        percent(transformer["policy"]["threshold"]),
    )

    c3.metric(
        "DistilBERT Temperature",
        f"{transformer['temperature']:.4f}",
    )

    st.subheader("Calibration quality")

    rows = [
        {
            "Model": "Calibrated SVM",
            **svm["metrics"],
        },
        {
            "Model": "DistilBERT Before",
            **transformer["before"],
        },
        {
            "Model": "DistilBERT After",
            **transformer["after"],
        },
    ]

    frame = pd.DataFrame(rows)

    metric = st.selectbox(
        "Calibration metric",
        ["ece", "log_loss", "mean_confidence", "accuracy"],
        format_func=lambda value: {
            "ece": "Expected Calibration Error",
            "log_loss": "Log Loss",
            "mean_confidence": "Mean Confidence",
            "accuracy": "Accuracy",
        }[value],
    )

    fig = px.bar(
        frame,
        x="Model",
        y=metric,
        color="Model",
        text_auto=".4f",
    )

    fig.update_layout(showlegend=False)

    show_chart(fig, height=350)

    st.dataframe(
        frame.round(6),
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Lower ECE and log loss indicate better calibration "
        "quality on the evaluated data. Mean confidence "
        "is not classification accuracy."
    )

    st.subheader("Validation policy and audit subsets")

    rows = []

    for name, values in [
        ("Linear SVM", svm),
        ("DistilBERT", transformer),
    ]:

        for subset in ["policy", "policy_audit"]:

            item = values[subset]

            rows.append({
                "Model": name,
                "Subset": subset,
                "Coverage (%)": item["coverage"] * 100,
                "Accepted Accuracy (%)":
                    item["accepted_accuracy"] * 100,
                "Accepted Records":
                    item.get("accepted_records"),
                "Status": item.get("status"),
            })

    st.dataframe(
        pd.DataFrame(rows).round(4),
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "Accepted accuracy applies only to accepted records. "
        "It does not measure accuracy across every record."
    )

    with st.expander("Raw calibration report"):

        st.json(report)


def render_policy():

    report = read_json(
        REPORTS / "final_policy_audit.json"
    )

    st.subheader("Final confidence policy audit")

    split = st.selectbox(
        "Policy evaluation dataset",
        ["test", "unseen_merchant_test"],
        format_func=SPLITS.get,
    )

    values = report[split]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Calibrated Accuracy",
        percent(values["calibrated_accuracy"]),
    )

    c2.metric(
        "Accepted Accuracy",
        percent(values["accepted_accuracy"]),
    )

    c3.metric(
        "Coverage",
        percent(values["coverage"]),
    )

    frame = pd.DataFrame({
        "Decision": ["Accepted", "Review Required"],
        "Records": [
            values["accepted_records"],
            values["review_records"],
        ],
    })

    fig = px.pie(
        frame,
        names="Decision",
        values="Records",
        hole=0.55,
        color="Decision",
        color_discrete_map={
            "Accepted": "#426B54",
            "Review Required": "#A67C32",
        },
    )

    show_chart(fig)

    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
    )

    st.subheader("Uncertainty evaluation")

    uncertainty = report["uncertainty"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Records",
        uncertainty["records"],
    )

    c2.metric(
        "Review Required",
        uncertainty["review_records"],
    )

    c3.metric(
        "Classified",
        uncertainty["classified_records"],
    )

    c4.metric(
        "Review Rate",
        percent(uncertainty["review_rate"]),
    )

    st.warning(
        "This is not a complete hybrid model benchmark. "
        "The saved test coverage uses confidence thresholds "
        "alone. Full hybrid policy evaluation is separate."
    )

    show_limitations(report)

    with st.expander("Raw policy audit"):

        st.json(report)


def render_errors():

    st.subheader("Classification error analysis")

    c1, c2 = st.columns(2)

    with c1:

        model = st.selectbox(
            "Error analysis model",
            list(MODELS),
            format_func=MODELS.get,
        )

    with c2:

        split = st.selectbox(
            "Error analysis dataset",
            list(SPLITS),
            index=1,
            format_func=SPLITS.get,
        )

    path = REPORTS / f"{model}_{split}_errors.csv"

    frame = pd.read_csv(path)

    st.metric(
        "Recorded Misclassifications",
        len(frame),
    )

    if frame.empty:

        st.info(
            "No errors recorded in this evaluation file."
        )

        return

    categories = sorted(
        frame["category"].dropna().unique().tolist()
    )

    selected = st.selectbox(
        "Actual category",
        ["All categories"] + categories,
    )

    filtered = frame

    if selected != "All categories":

        filtered = frame[
            frame["category"] == selected
        ]

    query = st.text_input(
        "Search transaction text",
        max_chars=200,
    )

    if query.strip():

        filtered = filtered[
            filtered["model_text"]
            .astype(str)
            .str.contains(
                query.strip(),
                case=False,
                regex=False,
            )
        ]

    st.caption(
        f"Displaying {len(filtered):,} matching errors."
    )

    st.dataframe(
        filtered,
        hide_index=True,
        width="stretch",
    )

    st.download_button(
        "Download filtered error records",
        data=filtered.to_csv(index=False),
        file_name=f"{model}_{split}_errors.csv",
        mime="text/csv",
    )

    counts = (
        filtered.groupby(
            ["category", "predicted_category"]
        )
        .size()
        .reset_index(name="Errors")
        .sort_values("Errors", ascending=False)
        .head(15)
    )

    if not counts.empty:

        counts["Confusion"] = (
            counts["category"]
            + " -> "
            + counts["predicted_category"]
        )

        fig = px.bar(
            counts,
            x="Errors",
            y="Confusion",
            orientation="h",
        )

        fig.update_yaxes(autorange="reversed")

        show_chart(fig, height=500)

    st.caption(
        "These examples come from synthetic evaluation "
        "datasets, not the signed-in user's transactions."
    )


def render_metadata(client, transformer):

    st.subheader("Model deployment metadata")

    try:

        st.json(client.models())

    except APIError as error:

        handle_api_error(error)

    st.subheader("Primary classical model")

    st.json(
        read_json(
            ARTIFACTS / "classical" / "model_metadata.json"
        )
    )

    st.subheader("DistilBERT training information")

    training = transformer["training_metadata"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Parameters",
        f"{transformer['parameter_count']:,}",
    )

    c2.metric(
        "Training Epochs",
        training["training_metrics"]["epoch"],
    )

    c3.metric(
        "Maximum Token Length",
        training["max_length"],
    )

    st.write(
        "**Base model:**",
        training["base_model"],
    )

    st.write(
        "**Evaluation device:**",
        transformer["device"],
    )

    with st.expander("Complete transformer metadata"):

        st.json(training)


def render_model_evaluation(client):

    st.title("Model Evaluation")

    st.caption(
        "Classification benchmarks, generalization, "
        "confidence calibration and error analysis."
    )

    st.warning(
        "All displayed benchmark results are based on "
        "synthetic financial transaction datasets. "
        "They are not guaranteed real-world accuracy."
    )

    section = st.radio(
        "Evaluation workspace",
        [
            "Overview",
            "Classification Reports",
            "Calibration",
            "Policy Audit",
            "Error Analysis",
            "Model Metadata",
        ],
        horizontal=True,
    )

    try:

        classical, transformer, results = load_evaluation()

        if section == "Overview":

            render_overview(
                classical,
                transformer,
                results,
            )

        elif section == "Classification Reports":

            render_classification(
                results,
                classical["categories"],
            )

        elif section == "Calibration":

            render_calibration()

        elif section == "Policy Audit":

            render_policy()

        elif section == "Error Analysis":

            render_errors()

        else:

            render_metadata(client, transformer)

    except FileNotFoundError as error:

        st.error(
            "Required evaluation artifact is missing."
        )

        st.caption(
            Path(error.filename).name
            if error.filename
            else "Unknown file"
        )

    except (
        json.JSONDecodeError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        KeyError,
        ValueError,
        TypeError,
    ):

        st.error(
            "An evaluation artifact is invalid or "
            "does not match the expected report structure."
        )

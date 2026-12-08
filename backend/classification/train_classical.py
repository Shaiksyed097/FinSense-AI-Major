"""Classical NLP classification and benchmarking."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer

from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

from backend.config.categories import (
    CATEGORY_NAMES,
    CATEGORY_TO_ID,
)

from backend.config.dataset_config import (
    PROJECT_ROOT,
    PROCESSED_DATA_DIR,
    DOCS_DIR,
)

from backend.nlp.normalizer import NLP_VERSION


SEED = 42

ARTIFACT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "artifacts"
    / "v2"
    / "classical"
)

REPORT_DIR = DOCS_DIR / "model_evaluation"

LABEL_IDS = list(range(len(CATEGORY_NAMES)))

ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_dataset(name):

    path = (
        PROCESSED_DATA_DIR
        / f"model_{name}.csv"
    )

    df = pd.read_csv(path)

    assert df["model_text"].notna().all()

    assert df["model_text"].str.strip().ne("").all()

    assert (
        df["category"].map(CATEGORY_TO_ID)
        == df["category_id"]
    ).all()

    assert set(df["category_id"]) == set(LABEL_IDS)

    return df


def build_features():

    return FeatureUnion([

        (
            "word_tfidf",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                min_df=2,
                max_features=30000,
                sublinear_tf=True,
                dtype=np.float32,
            ),
        ),

        (
            "character_tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                min_df=3,
                max_features=40000,
                sublinear_tf=True,
                dtype=np.float32,
            ),
        ),

    ])


def build_models():

    return {

        "naive_bayes": MultinomialNB(
            alpha=0.3,
        ),

        "logistic_regression": LogisticRegression(
            C=4.0,
            max_iter=1000,
            class_weight="balanced",
            random_state=SEED,
        ),

        "linear_svm": LinearSVC(
            C=1.0,
            class_weight="balanced",
            max_iter=5000,
            random_state=SEED,
        ),

        "random_forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=35,
            min_samples_leaf=2,
            max_features="sqrt",
            class_weight="balanced_subsample",
            n_jobs=6,
            random_state=SEED,
        ),

    }


def evaluate(model, frame):

    X = frame["model_text"].tolist()
    y = frame["category_id"].to_numpy()

    started = time.perf_counter()

    predictions = model.predict(X)

    elapsed = time.perf_counter() - started

    metrics = {

        "records": len(frame),

        "accuracy": float(
            accuracy_score(y, predictions)
        ),

        "macro_precision": float(
            precision_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "macro_recall": float(
            recall_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "macro_f1": float(
            f1_score(
                y,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "weighted_f1": float(
            f1_score(
                y,
                predictions,
                average="weighted",
                zero_division=0,
            )
        ),

        "batch_inference_seconds": elapsed,

        "milliseconds_per_record": (
            elapsed * 1000 / len(frame)
        ),

    }

    return metrics, predictions


def save_evaluation(name, split, frame, predictions):

    y = frame["category_id"].to_numpy()

    report = classification_report(
        y,
        predictions,
        labels=LABEL_IDS,
        target_names=list(CATEGORY_NAMES),
        output_dict=True,
        zero_division=0,
    )

    path = (
        REPORT_DIR
        / f"{name}_{split}_classification_report.json"
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    matrix = confusion_matrix(
        y,
        predictions,
        labels=LABEL_IDS,
    )

    plt.figure(figsize=(15, 12))

    sns.heatmap(
        matrix,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=CATEGORY_NAMES,
        yticklabels=CATEGORY_NAMES,
    )

    plt.title(f"{name} - {split}")
    plt.xlabel("Predicted category")
    plt.ylabel("Actual category")
    plt.xticks(rotation=75)

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR
        / f"{name}_{split}_confusion_matrix.png",
        dpi=150,
    )

    plt.close()

    errors = frame.copy()

    errors["predicted_category_id"] = predictions

    errors["predicted_category"] = [
        CATEGORY_NAMES[int(label)]
        for label in predictions
    ]

    errors = errors[
        errors["category_id"]
        != errors["predicted_category_id"]
    ]

    errors.to_csv(
        REPORT_DIR / f"{name}_{split}_errors.csv",
        index=False,
    )


def train_all():

    train = load_dataset("train")
    validation = load_dataset("validation")

    print("\n========== TRAINING DATA ==========")

    print("Training records:", len(train))
    print("Validation records:", len(validation))
    print("Categories:", len(CATEGORY_NAMES))

    X_train = train["model_text"].tolist()
    y_train = train["category_id"].to_numpy()

    results = {}

    print("\n========== MODEL TRAINING ==========")

    for name, estimator in build_models().items():

        print(f"\nTraining {name}...", flush=True)

        pipeline = Pipeline([

            ("features", build_features()),

            ("classifier", estimator),

        ])

        started = time.perf_counter()

        pipeline.fit(X_train, y_train)

        training_seconds = (
            time.perf_counter() - started
        )

        metrics, predictions = evaluate(
            pipeline,
            validation,
        )

        model_path = ARTIFACT_DIR / f"{name}.joblib"

        joblib.dump(
            pipeline,
            model_path,
            compress=3,
        )

        results[name] = {

            "training_seconds": training_seconds,

            "artifact_size_mb": (
                model_path.stat().st_size / 1024**2
            ),

            "validation": metrics,

        }

        save_evaluation(
            name,
            "validation",
            validation,
            predictions,
        )

        print(
            "Training seconds:",
            round(training_seconds, 2),
        )

        print(
            "Validation accuracy:",
            round(metrics["accuracy"], 4),
        )

        print(
            "Validation macro F1:",
            round(metrics["macro_f1"], 4),
        )

        print("Saved:", model_path.name)

        del pipeline

    # Select exclusively using validation results.

    best_name = max(
        results,
        key=lambda name: (
            results[name]["validation"]["macro_f1"]
        ),
    )

    print("\n========== MODEL SELECTION ==========")

    print("Selected model:", best_name)

    print(
        "Selection criterion: validation macro F1"
    )

    # Test datasets are accessed after model selection.

    test_sets = {

        "test": load_dataset("test"),

        "unseen_merchant_test": load_dataset(
            "unseen_merchant_test"
        ),

    }

    print("\n========== FINAL BENCHMARK ==========")

    for name in results:

        pipeline = joblib.load(
            ARTIFACT_DIR / f"{name}.joblib"
        )

        for split, frame in test_sets.items():

            metrics, predictions = evaluate(
                pipeline,
                frame,
            )

            results[name][split] = metrics

            save_evaluation(
                name,
                split,
                frame,
                predictions,
            )

            print(
                f"{name:22s} | "
                f"{split:22s} | "
                f"Accuracy: {metrics['accuracy']:.4f} | "
                f"F1: {metrics['macro_f1']:.4f}"
            )

        del pipeline

    summary = []

    for name, result in results.items():

        summary.append({

            "model": name,

            "validation_accuracy":
                result["validation"]["accuracy"],

            "validation_macro_f1":
                result["validation"]["macro_f1"],

            "test_accuracy":
                result["test"]["accuracy"],

            "test_macro_f1":
                result["test"]["macro_f1"],

            "unseen_merchant_accuracy":
                result["unseen_merchant_test"]["accuracy"],

            "unseen_merchant_macro_f1":
                result["unseen_merchant_test"]["macro_f1"],

            "training_seconds":
                result["training_seconds"],

            "inference_ms_per_record":
                result["test"]["milliseconds_per_record"],

            "artifact_size_mb":
                result["artifact_size_mb"],

        })

    benchmark = pd.DataFrame(summary)

    benchmark = benchmark.sort_values(
        "validation_macro_f1",
        ascending=False,
    )

    benchmark.to_csv(
        REPORT_DIR / "classical_model_benchmark.csv",
        index=False,
    )

    report = {

        "model_version": "2.0.0",

        "nlp_version": NLP_VERSION,

        "random_seed": SEED,

        "selected_model": best_name,

        "selection_metric": "validation_macro_f1",

        "categories": list(CATEGORY_NAMES),

        "training_records": len(train),

        "validation_records": len(validation),

        "results": results,

        "limitations": [

            "Training and evaluation data are synthetic.",

            "Unseen merchants may share contextual patterns.",

            "Confidence calibration is not yet implemented.",

            "Reported inference latency is batch throughput.",

        ],

    }

    (REPORT_DIR / "classical_metrics.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    metadata = {

        "model_name": best_name,

        "artifact": f"{best_name}.joblib",

        "model_version": "2.0.0",

        "nlp_version": NLP_VERSION,

        "category_names": list(CATEGORY_NAMES),

        "model_input": "normalized_transaction_text",

        "selection_metric": "validation_macro_f1",

    }

    (ARTIFACT_DIR / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    # Comparison visualization.

    chart = benchmark.set_index("model")[[

        "validation_macro_f1",

        "test_macro_f1",

        "unseen_merchant_macro_f1",

    ]]

    chart.plot.bar(
        figsize=(12, 7),
        color=["steelblue", "teal", "orange"],
    )

    plt.title("Classical NLP Model Comparison")

    plt.ylabel("Macro F1")

    plt.ylim(0, 1.05)

    plt.xticks(rotation=15)

    plt.tight_layout()

    plt.savefig(
        REPORT_DIR / "classical_model_comparison.png",
        dpi=180,
    )

    plt.close()

    print("\n========== FINAL RESULTS ==========")

    print(
        benchmark.round(4).to_string(index=False)
    )

    print("\nSelected model:", best_name)

    print("Artifacts:", ARTIFACT_DIR)

    print("Reports:", REPORT_DIR)

    print("\nALL CLASSICAL MODELS TRAINED SUCCESSFULLY")


if __name__ == "__main__":
    train_all()

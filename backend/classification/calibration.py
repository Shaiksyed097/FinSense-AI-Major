"""Confidence calibration for FinSense AI classifiers."""

import json

import joblib
import numpy as np
import pandas as pd

from scipy.optimize import minimize_scalar
from scipy.special import softmax

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import train_test_split

from backend.config.dataset_config import (
    PROJECT_ROOT,
    PROCESSED_DATA_DIR,
    DOCS_DIR,
)


ROOT = PROJECT_ROOT / "backend" / "artifacts" / "v2"

CACHE = ROOT / "evaluation_cache"

OUTPUT = ROOT / "calibration"

OUTPUT.mkdir(parents=True, exist_ok=True)

LABELS = list(range(20))


def expected_calibration_error(probs, labels, bins=15):

    confidence = probs.max(axis=1)

    predictions = probs.argmax(axis=1)

    correct = predictions == labels

    error = 0.0

    edges = np.linspace(0, 1, bins + 1)

    for low, high in zip(edges[:-1], edges[1:]):

        mask = (
            (confidence > low)
            & (confidence <= high)
        )

        if mask.any():

            error += mask.mean() * abs(
                correct[mask].mean()
                - confidence[mask].mean()
            )

    return float(error)


def calibration_metrics(probs, labels):

    return {
        "accuracy": float(
            (probs.argmax(axis=1) == labels).mean()
        ),
        "log_loss": float(
            log_loss(labels, probs, labels=LABELS)
        ),
        "ece": expected_calibration_error(
            probs, labels
        ),
        "mean_confidence": float(
            probs.max(axis=1).mean()
        ),
    }


def select_threshold(probs, labels):

    confidence = probs.max(axis=1)

    correct = probs.argmax(axis=1) == labels

    candidates = []

    for threshold in np.arange(0.50, 1.0, 0.01):

        accepted = confidence >= threshold

        if accepted.sum() < 100:
            continue

        accuracy = float(
            correct[accepted].mean()
        )

        coverage = float(accepted.mean())

        if accuracy >= 0.99:

            candidates.append({
                "threshold": float(round(threshold, 2)),
                "accepted_accuracy": accuracy,
                "coverage": coverage,
            })

    if not candidates:

        return {
            "threshold": 1.01,
            "accepted_accuracy": None,
            "coverage": 0.0,
            "status": "TARGET_NOT_MET_REVIEW_ALL",
        }

    best = max(
        candidates,
        key=lambda item: item["coverage"],
    )

    best["status"] = "TARGET_MET_ON_POLICY_SUBSET"

    return best


def main():

    validation = pd.read_csv(
        PROCESSED_DATA_DIR / "model_validation.csv"
    )

    labels = validation["category_id"].to_numpy()

    texts = validation["model_text"].tolist()

    # Separate calibration fitting, policy selection,
    # and internal calibration assessment.

    fit_idx, remaining = train_test_split(
        np.arange(len(validation)),
        test_size=0.50,
        random_state=42,
        stratify=labels,
    )

    policy_idx, audit_idx = train_test_split(
        remaining,
        test_size=0.50,
        random_state=42,
        stratify=labels[remaining],
    )

    print("Calibration fit:", len(fit_idx))
    print("Threshold selection:", len(policy_idx))
    print("Internal audit:", len(audit_idx))

    print("\n========== LINEAR SVM ==========")

    svm = joblib.load(
        ROOT / "classical" / "linear_svm.joblib"
    )

    assert list(svm.classes_) == LABELS

    scores = svm.decision_function(texts)

    calibrator = LogisticRegression(
        max_iter=1000,
        random_state=42,
    )

    calibrator.fit(
        scores[fit_idx],
        labels[fit_idx],
    )

    assert list(calibrator.classes_) == LABELS

    svm_probs = calibrator.predict_proba(scores)

    joblib.dump(
        calibrator,
        OUTPUT / "svm_calibrator.joblib",
        compress=3,
    )

    svm_policy = select_threshold(
        svm_probs[policy_idx],
        labels[policy_idx],
    )

    svm_metrics = calibration_metrics(
        svm_probs[audit_idx],
        labels[audit_idx],
    )

    print("SVM calibration:", svm_metrics)
    print("SVM policy:", svm_policy)

    print("\n========== DISTILBERT ==========")

    cached = np.load(
        CACHE / "distilbert_validation.npz",
        allow_pickle=False,
    )

    logits = cached["logits"]

    assert np.array_equal(
        cached["labels"],
        labels,
    )

    assert np.array_equal(
        cached["transaction_ids"],
        validation["transaction_id"].astype(str).to_numpy(),
    )

    def objective(temperature):

        probs = softmax(
            logits[fit_idx] / temperature,
            axis=1,
        )

        return log_loss(
            labels[fit_idx],
            probs,
            labels=LABELS,
        )

    optimization = minimize_scalar(
        objective,
        bounds=(0.05, 10.0),
        method="bounded",
    )

    assert optimization.success

    temperature = float(optimization.x)

    bert_probs = softmax(
        logits / temperature,
        axis=1,
    )

    bert_before = calibration_metrics(
        softmax(logits[audit_idx], axis=1),
        labels[audit_idx],
    )

    bert_after = calibration_metrics(
        bert_probs[audit_idx],
        labels[audit_idx],
    )

    bert_policy = select_threshold(
        bert_probs[policy_idx],
        labels[policy_idx],
    )

    print("Temperature:", temperature)
    print("Before calibration:", bert_before)
    print("After calibration:", bert_after)
    print("DistilBERT policy:", bert_policy)

    def audit_policy(probs, policy):

        p = probs[audit_idx]

        y = labels[audit_idx]

        accepted = (
            p.max(axis=1) >= policy["threshold"]
        )

        return {
            "accepted_records": int(accepted.sum()),
            "coverage": float(accepted.mean()),
            "accepted_accuracy": (
                float(
                    (p.argmax(axis=1)[accepted]
                     == y[accepted]).mean()
                )
                if accepted.any() else None
            ),
        }

    report = {
        "version": "2.0.0",
        "calibration_source": "validation",
        "primary_model": "linear_svm",
        "secondary_model": "distilbert",
        "svm": {
            "metrics": svm_metrics,
            "policy": svm_policy,
            "policy_audit": audit_policy(
                svm_probs, svm_policy
            ),
        },
        "distilbert": {
            "temperature": temperature,
            "before": bert_before,
            "after": bert_after,
            "policy": bert_policy,
            "policy_audit": audit_policy(
                bert_probs, bert_policy
            ),
        },
    }

    (OUTPUT / "calibration_config.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    (
        DOCS_DIR
        / "model_evaluation"
        / "calibration_report.json"
    ).write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n========== POLICY AUDIT ==========")

    print(json.dumps(report, indent=2))

    print("\nCONFIDENCE CALIBRATION COMPLETED")


if __name__ == "__main__":
    main()

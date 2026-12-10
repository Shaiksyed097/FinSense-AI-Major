"""Faithful local explanations for calibrated Linear SVM."""

import numpy as np

from backend.classification.predictor import load_classical
from backend.nlp.pipeline import process_transaction


def explain_transaction(text, top_k=10, payment_note=None):

    if not isinstance(text, str):
        raise TypeError("Transaction must be text")

    if len(text) > 2000:
        raise ValueError("Transaction text too long")

    if not 1 <= top_k <= 50:
        raise ValueError("top_k must be between 1 and 50")

    nlp = process_transaction(
        text,
        payment_note=payment_note,
    )

    normalized = nlp["normalized_text"]

    if not normalized:
        return {
            "status": "INSUFFICIENT_CONTEXT",
            "features": [],
        }

    pipeline, calibrator = load_classical()

    steps = list(pipeline.named_steps.values())

    if len(steps) != 2:
        raise RuntimeError("Unexpected pipeline structure")

    vectorizer, classifier = steps

    features = vectorizer.transform([normalized])

    feature_names = vectorizer.get_feature_names_out()

    scores = classifier.decision_function(features)

    probabilities = calibrator.predict_proba(scores)[0]

    order = np.argsort(probabilities)[::-1]

    predicted = int(order[0])

    alternative = int(order[1])

    # Compose the calibration coefficients with
    # the original Linear SVM coefficients.

    effective_weights = (
        calibrator.coef_ @ classifier.coef_
    )

    effective_intercepts = (
        calibrator.coef_ @ classifier.intercept_
        + calibrator.intercept_
    )

    contrast_weights = (
        effective_weights[predicted]
        - effective_weights[alternative]
    )

    contrast_intercept = float(
        effective_intercepts[predicted]
        - effective_intercepts[alternative]
    )

    sparse = features.tocsr()

    contributions = []

    for feature_index, value in zip(
        sparse.indices,
        sparse.data,
    ):

        contribution = float(
            value * contrast_weights[feature_index]
        )

        contributions.append({
            "feature": str(feature_names[feature_index]),
            "contribution": contribution,
            "effect": (
                "SUPPORTS_PREDICTION"
                if contribution > 0
                else "SUPPORTS_ALTERNATIVE"
            ),
        })

    contributions.sort(
        key=lambda item: abs(item["contribution"]),
        reverse=True,
    )

    total_contribution = sum(
        item["contribution"]
        for item in contributions
    )

    reconstructed_margin = (
        total_contribution + contrast_intercept
    )

    actual_margin = float(
        np.log(probabilities[predicted])
        - np.log(probabilities[alternative])
    )

    from backend.config.categories import ID_TO_CATEGORY

    predicted_id = int(
        calibrator.classes_[predicted]
    )

    alternative_id = int(
        calibrator.classes_[alternative]
    )

    return {
        "status": "EXPLANATION_AVAILABLE",
        "model": "calibrated_linear_svm",
        "normalized_text": normalized,
        "nlp": nlp,
        "predicted_category": ID_TO_CATEGORY[predicted_id],
        "alternative_category": ID_TO_CATEGORY[alternative_id],
        "confidence": float(probabilities[predicted]),
        "features": contributions[:top_k],
        "active_feature_count": len(contributions),
        "reconstructed_margin": reconstructed_margin,
        "actual_margin": actual_margin,
        "reconstruction_error": abs(
            reconstructed_margin - actual_margin
        ),
        "explanation_type": "PAIRWISE_LINEAR_LOG_ODDS",
        "limitations": [
            "Explains calibrated SVM scores.",
            "Does not explain DistilBERT predictions.",
            "Does not explain final review policy.",
            "Feature contributions are not causal evidence.",
        ],
    }

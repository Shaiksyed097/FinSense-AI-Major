"""Unified financial transaction classification engine."""

import json
from functools import lru_cache

import joblib
import numpy as np
import torch

from scipy.special import softmax

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)

from backend.config.categories import CATEGORY_NAMES

from backend.config.dataset_config import PROJECT_ROOT

from backend.nlp.pipeline import process_transaction
from backend.nlp.context_validator import evaluate_context


ROOT = PROJECT_ROOT / "backend" / "artifacts" / "v2"


@lru_cache(maxsize=1)
def load_classical():

    model = joblib.load(
        ROOT / "classical" / "linear_svm.joblib"
    )

    calibrator = joblib.load(
        ROOT / "calibration" / "svm_calibrator.joblib"
    )

    return model, calibrator


@lru_cache(maxsize=1)
def load_transformer():

    path = ROOT / "distilbert"

    tokenizer = AutoTokenizer.from_pretrained(
        path,
        local_files_only=True,
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        path,
        local_files_only=True,
    )

    model.to("cpu")
    model.eval()

    assert all(
        model.config.id2label[i] == name
        for i, name in enumerate(CATEGORY_NAMES)
    )

    return tokenizer, model


@lru_cache(maxsize=1)
def load_config():

    return json.loads(
        (
            ROOT
            / "calibration"
            / "calibration_config.json"
        ).read_text(encoding="utf-8")
    )


def predict_svm(text):

    model, calibrator = load_classical()

    scores = model.decision_function([text])

    return calibrator.predict_proba(scores)[0]


def predict_distilbert(text):

    tokenizer, model = load_transformer()

    inputs = tokenizer(
        text,
        truncation=True,
        max_length=64,
        return_tensors="pt",
    )

    with torch.inference_mode():

        logits = model(**inputs).logits.cpu().numpy()[0]

    temperature = load_config()["distilbert"]["temperature"]

    return softmax(logits / temperature)


def summarize_prediction(probs):

    indices = np.argsort(probs)[::-1][:3]

    return {

        "category": CATEGORY_NAMES[int(indices[0])],

        "confidence": float(probs[indices[0]]),

        "top_3": [
            {
                "category": CATEGORY_NAMES[int(index)],
                "confidence": float(probs[index]),
            }
            for index in indices
        ],

    }


def predict_transaction(raw_text, mode="svm", payment_note=None):

    if mode not in {"svm", "distilbert", "hybrid"}:

        raise ValueError("Unsupported prediction mode")

    if not isinstance(raw_text, str):

        raise TypeError("Transaction text must be a string")

    if len(raw_text) > 2000:

        raise ValueError("Transaction text exceeds 2000 characters")

    nlp = process_transaction(raw_text, payment_note=payment_note)

    context = evaluate_context(nlp)

    nlp["context_evidence"] = context

    text = nlp["normalized_text"]

    config = load_config()

    reasons = []

    if not text:

        return {
            "category": "Unknown",
            "status": "NEEDS_REVIEW",
            "confidence": None,
            "review_reasons": ["EMPTY_NORMALIZED_TEXT"],
            "nlp": nlp,
        }

    predictions = {}

    if mode in {"svm", "hybrid"}:

        predictions["svm"] = summarize_prediction(
            predict_svm(text)
        )

    if mode in {"distilbert", "hybrid"}:

        predictions["distilbert"] = summarize_prediction(
            predict_distilbert(text)
        )

    primary = (
        "distilbert"
        if mode == "distilbert"
        else "svm"
    )

    selected = predictions[primary]

    threshold = config[primary]["policy"]["threshold"]

    if selected["confidence"] < threshold:

        reasons.append("LOW_CONFIDENCE")

    if mode == "hybrid":

        if (
            predictions["svm"]["category"]
            != predictions["distilbert"]["category"]
        ):

            reasons.append("MODEL_DISAGREEMENT")

        secondary_threshold = (
            config["distilbert"]["policy"]["threshold"]
        )

        if (
            predictions["distilbert"]["confidence"]
            < secondary_threshold
        ):

            reasons.append("SECONDARY_LOW_CONFIDENCE")

    generic_words = {
        "upi", "neft", "imps", "rtgs", "card",
        "dr", "cr", "debit", "credit",
        "payment", "transfer", "online",
        "received", "sent", "bank", "via",
        "amount", "purchase", "successful",
        "completed", "entry", "for", "to",
        "from", "towards", "pos", "ach", "nach",
    }

    if (
        not (set(text.split()) - generic_words)
        or not context["sufficient_context"]
    ):

        reasons.append("INSUFFICIENT_CONTEXT")

    return {

        "category": (
            "Unknown"
            if reasons
            else selected["category"]
        ),

        "suggested_category": selected["category"],

        "confidence": selected["confidence"],

        "status": (
            "NEEDS_REVIEW"
            if reasons
            else "CLASSIFIED"
        ),

        "review_reasons": reasons,

        "prediction_mode": mode,

        "primary_model": primary,

        "top_3": selected["top_3"],

        "model_predictions": predictions,

        "nlp": nlp,

        "model_version": "2.0.0",

    }

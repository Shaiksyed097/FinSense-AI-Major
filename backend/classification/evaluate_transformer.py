"""Evaluate the trained DistilBERT transaction classifier."""

import json
import time

import numpy as np
import pandas as pd
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)

from backend.config.categories import CATEGORY_NAMES

from backend.config.dataset_config import (
    PROJECT_ROOT,
    PROCESSED_DATA_DIR,
    DOCS_DIR,
)

from backend.classification.train_classical import (
    save_evaluation,
)


MODEL_DIR = (
    PROJECT_ROOT
    / "backend"
    / "artifacts"
    / "v2"
    / "distilbert"
)

REPORT_DIR = DOCS_DIR / "model_evaluation"

CACHE_DIR = (
    PROJECT_ROOT
    / "backend"
    / "artifacts"
    / "v2"
    / "evaluation_cache"
)

BATCH_SIZE = 64
MAX_LENGTH = 64

REPORT_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

torch.set_num_threads(6)


def load_transformer():

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL_DIR,
        local_files_only=True,
    )

    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR,
        local_files_only=True,
    )

    model.to("cpu")
    model.eval()

    assert model.config.num_labels == 20

    assert all(
        model.config.id2label[i] == name
        for i, name in enumerate(CATEGORY_NAMES)
    )

    return tokenizer, model


def evaluate_split(tokenizer, model, split):

    df = pd.read_csv(
        PROCESSED_DATA_DIR / f"model_{split}.csv"
    )

    texts = df["model_text"].tolist()

    labels = df["category_id"].to_numpy()

    all_logits = []

    print(
        f"\nEvaluating {split}: {len(df):,} records",
        flush=True,
    )

    started = time.perf_counter()

    with torch.inference_mode():

        for start in range(0, len(texts), BATCH_SIZE):

            batch = texts[start:start + BATCH_SIZE]

            inputs = tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=MAX_LENGTH,
                return_tensors="pt",
            )

            logits = model(**inputs).logits

            all_logits.append(
                logits.cpu().numpy()
            )

            completed = min(
                start + BATCH_SIZE,
                len(texts),
            )

            if (
                start % (BATCH_SIZE * 10) == 0
                or completed == len(texts)
            ):

                print(
                    f"Progress: {completed:,}/{len(texts):,}",
                    flush=True,
                )

    elapsed = time.perf_counter() - started

    logits = np.concatenate(all_logits, axis=0)

    predictions = logits.argmax(axis=1)

    metrics = {

        "records": len(df),

        "accuracy": float(
            accuracy_score(labels, predictions)
        ),

        "macro_precision": float(
            precision_score(
                labels,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "macro_recall": float(
            recall_score(
                labels,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "macro_f1": float(
            f1_score(
                labels,
                predictions,
                average="macro",
                zero_division=0,
            )
        ),

        "weighted_f1": float(
            f1_score(
                labels,
                predictions,
                average="weighted",
                zero_division=0,
            )
        ),

        "batch_inference_seconds": elapsed,

        "milliseconds_per_record": (
            elapsed * 1000 / len(df)
        ),

    }

    np.savez_compressed(
        CACHE_DIR / f"distilbert_{split}.npz",
        logits=logits,
        labels=labels,
        transaction_ids=df["transaction_id"].astype(str).to_numpy(dtype=str),
    )

    save_evaluation(
        "distilbert",
        split,
        df,
        predictions,
    )

    print("\nMetrics:")

    for key, value in metrics.items():

        print(
            key,
            ":",
            round(value, 4),
        )

    return metrics


def main():

    print("Loading trained DistilBERT...")

    tokenizer, model = load_transformer()

    parameter_count = sum(
        p.numel()
        for p in model.parameters()
    )

    print("Parameters:", f"{parameter_count:,}")

    metadata = json.loads(
        (MODEL_DIR / "training_metadata.json").read_text(
            encoding="utf-8"
        )
    )

    results = {}

    for split in (
        "validation",
        "test",
        "unseen_merchant_test",
    ):

        results[split] = evaluate_split(
            tokenizer,
            model,
            split,
        )

    report = {

        "model_name": "distilbert",

        "model_version": "2.0.0",

        "parameter_count": parameter_count,

        "device": "cpu",

        "batch_size": BATCH_SIZE,

        "max_length": MAX_LENGTH,

        "training_metadata": metadata,

        "results": results,

        "limitations": [

            "All benchmark datasets are synthetic.",

            "Unseen merchant evaluation may share context families.",

            "Softmax confidence is not calibrated.",

            "Inference timing measures batch throughput.",

        ],

    }

    (REPORT_DIR / "distilbert_metrics.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("\n========== FINAL TRANSFORMER RESULTS ==========")

    for split, metrics in results.items():

        print(
            f"{split:25s} | "
            f"Accuracy: {metrics['accuracy']:.4%} | "
            f"Macro F1: {metrics['macro_f1']:.4%}"
        )

    print("\nDISTILBERT BENCHMARK COMPLETED")


if __name__ == "__main__":
    main()

"""System health, category and model metadata endpoints."""

import json

from pathlib import Path

from fastapi import APIRouter, Depends

from fastapi.responses import JSONResponse

from sqlalchemy import text

from sqlalchemy.orm import Session

from backend.database.session import get_db

from backend.config.categories import (
    CATEGORY_NAMES,
    NUM_CATEGORIES,
)


router = APIRouter(tags=["System"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]

ARTIFACT_ROOT = (
    PROJECT_ROOT / "backend" / "artifacts" / "v2"
)


@router.get("/health")
def health(
    db: Session = Depends(get_db),
):

    try:

        db.execute(text("SELECT 1"))

        database_ready = True

    except Exception:

        database_ready = False

    classical_ready = (
        ARTIFACT_ROOT / "classical" / "model_metadata.json"
    ).is_file()

    transformer_ready = (
        ARTIFACT_ROOT / "distilbert" / "model.safetensors"
    ).is_file()

    calibration_ready = (
        ARTIFACT_ROOT / "calibration" / "calibration_config.json"
    ).is_file()

    ready = all([
        database_ready,
        classical_ready,
        calibration_ready,
    ])

    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "HEALTHY" if ready else "DEGRADED",
            "service": "FinSense AI API",
            "version": "2.0.0",
            "database_connected": database_ready,
            "classical_metadata_available": classical_ready,
            "transformer_weights_available": transformer_ready,
            "calibration_config_available": calibration_ready,
            "num_categories": NUM_CATEGORIES,
        },
    )


@router.get("/categories")
def categories():

    return {
        "num_categories": NUM_CATEGORIES,
        "categories": list(CATEGORY_NAMES),
        "review_category": "Unknown",
    }


@router.get("/models")
def models():

    metadata_path = (
        ARTIFACT_ROOT / "classical" / "model_metadata.json"
    )

    metadata = {}

    if metadata_path.is_file():

        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8-sig")
        )

    return {
        "model_version": "2.0.0",
        "primary_model": metadata.get(
            "model_name",
            "Linear SVM",
        ),
        "secondary_model": "DistilBERT",
        "supported_modes": [
            "svm",
            "distilbert",
            "hybrid",
        ],
        "num_categories": NUM_CATEGORIES,
        "evaluation_data": "Synthetic financial transactions",
    }

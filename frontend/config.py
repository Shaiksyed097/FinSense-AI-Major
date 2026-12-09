"""Frontend application configuration."""

import os

from pathlib import Path
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(
    ROOT / ".env",
    encoding="utf-8-sig",
    override=False,
)

APP_NAME = "FinSense AI"

APP_VERSION = "2.0.0"

API_BASE_URL = os.getenv(
    "FINSENSE_API_URL",
    "http://127.0.0.1:8000/api/v1",
).strip().rstrip("/")

API_TIMEOUT = 30

UPLOAD_TIMEOUT = 300

AI_TIMEOUT = 240

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

SUPPORTED_FORMATS = ["csv", "xlsx", "pdf"]

PREDICTION_MODES = {
    "Linear SVM": "svm",
    "DistilBERT": "distilbert",
    "Hybrid verification": "hybrid",
}

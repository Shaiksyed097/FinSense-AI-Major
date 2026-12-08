
"""Dataset generation configuration for FinSense AI 2.0."""

from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from backend.config.categories import CATEGORY_NAMES


# ==================================================
# PROJECT PATHS
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"

SYNTHETIC_DATA_DIR = DATA_DIR / "synthetic"

PROCESSED_DATA_DIR = DATA_DIR / "processed"

EVALUATION_DATA_DIR = DATA_DIR / "evaluation"

DOCS_DIR = PROJECT_ROOT / "docs"


# ==================================================
# CATEGORY DISTRIBUTION
# ==================================================

CATEGORY_WEIGHTS = {
    "Food & Dining": 10,
    "Travel & Transport": 7,
    "EMI & Loans": 5,
    "Investment": 5,
    "Shopping": 8,
    "Groceries": 8,
    "Healthcare": 4,
    "Education": 4,
    "Entertainment": 4,
    "Utilities": 6,
    "Rent & Housing": 4,
    "Salary & Income": 5,
    "Insurance": 3,
    "Subscriptions": 4,
    "Fuel": 4,
    "Personal Care": 3,
    "Transfers": 6,
    "Cash Withdrawal": 3,
    "Refunds": 3,
    "Bank Charges": 4,
}


# ==================================================
# DATASET CONFIGURATION SCHEMA
# ==================================================

class DatasetConfig(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    dataset_version: str = "2.0.0"

    random_seed: int = Field(
        default=42,
        ge=0,
    )

    total_records: int = Field(
        default=60000,
        ge=1000,
    )

    pilot_records: int = Field(
        default=1000,
        ge=100,
    )

    number_of_accounts: int = Field(
        default=500,
        ge=1,
    )

    start_date: date = date(2024, 1, 1)

    end_date: date = date(2026, 11, 30)

    currency: Literal["INR"] = "INR"

    train_ratio: float = Field(
        default=0.70,
        gt=0,
        lt=1,
    )

    validation_ratio: float = Field(
        default=0.15,
        gt=0,
        lt=1,
    )

    test_ratio: float = Field(
        default=0.15,
        gt=0,
        lt=1,
    )

    category_weights: dict[str, int] = Field(
        default_factory=lambda: CATEGORY_WEIGHTS.copy()
    )

    # ----------------------------------------------
    # NARRATION CONTENT PROBABILITIES
    # ----------------------------------------------

    merchant_and_context_probability: float = Field(
        default=0.70,
        ge=0,
        le=1,
    )

    merchant_only_probability: float = Field(
        default=0.10,
        ge=0,
        le=1,
    )

    context_only_probability: float = Field(
        default=0.15,
        ge=0,
        le=1,
    )

    ambiguous_narration_probability: float = Field(
        default=0.05,
        ge=0,
        le=1,
    )

    # ----------------------------------------------
    # TEXT AUGMENTATION PROBABILITIES
    # ----------------------------------------------

    abbreviation_probability: float = Field(
        default=0.25,
        ge=0,
        le=1,
    )

    typo_probability: float = Field(
        default=0.08,
        ge=0,
        le=1,
    )

    case_variation_probability: float = Field(
        default=0.40,
        ge=0,
        le=1,
    )

    separator_variation_probability: float = Field(
        default=0.30,
        ge=0,
        le=1,
    )

    extra_noise_probability: float = Field(
        default=0.20,
        ge=0,
        le=1,
    )

    truncation_probability: float = Field(
        default=0.05,
        ge=0,
        le=1,
    )

    # ----------------------------------------------
    # DATA QUALITY TARGETS
    # ----------------------------------------------

    minimum_unique_cleaned_texts: int = Field(
        default=10000,
        ge=1,
    )

    maximum_cleaned_split_overlap: float = Field(
        default=0.0,
        ge=0,
        le=1,
    )

    # ----------------------------------------------
    # CROSS-FIELD VALIDATION
    # ----------------------------------------------

    @model_validator(mode="after")
    def validate_configuration(self):

        if self.start_date >= self.end_date:
            raise ValueError(
                "Start date must precede end date."
            )

        if self.pilot_records > self.total_records:
            raise ValueError(
                "Pilot records exceed total records."
            )

        if self.number_of_accounts > self.total_records:
            raise ValueError(
                "Account count exceeds total records."
            )

        split_total = (
            self.train_ratio
            + self.validation_ratio
            + self.test_ratio
        )

        if abs(split_total - 1.0) > 1e-9:
            raise ValueError(
                "Dataset split ratios must sum to 1."
            )

        if set(self.category_weights) != set(CATEGORY_NAMES):
            raise ValueError(
                "Category weights must cover "
                "the complete taxonomy."
            )

        if any(
            weight <= 0
            for weight in self.category_weights.values()
        ):
            raise ValueError(
                "Category weights must be positive."
            )

        if sum(self.category_weights.values()) != 100:
            raise ValueError(
                "Category weights must sum to 100."
            )

        narration_total = (
            self.merchant_and_context_probability
            + self.merchant_only_probability
            + self.context_only_probability
            + self.ambiguous_narration_probability
        )

        if abs(narration_total - 1.0) > 1e-9:
            raise ValueError(
                "Narration probabilities must sum to 1."
            )

        if (
            self.minimum_unique_cleaned_texts
            > self.total_records
        ):
            raise ValueError(
                "Unique text target exceeds dataset size."
            )

        return self


# ==================================================
# EXACT INTEGER ALLOCATION
# ==================================================

def allocate_records(
    total: int,
    weights: dict[str, int],
) -> dict[str, int]:
    """Allocate integer counts using largest remainders."""

    if total < 0:
        raise ValueError(
            "Total records cannot be negative."
        )

    if not weights or any(
        weight <= 0 for weight in weights.values()
    ):
        raise ValueError(
            "Weights must be non-empty and positive."
        )

    weight_sum = sum(weights.values())

    counts = {}
    remainders = {}

    for key, weight in weights.items():

        count, remainder = divmod(
            total * weight,
            weight_sum,
        )

        counts[key] = count
        remainders[key] = remainder

    remaining = total - sum(counts.values())

    ranked_keys = sorted(
        weights,
        key=lambda key: (
            -remainders[key],
            key,
        ),
    )

    for key in ranked_keys[:remaining]:
        counts[key] += 1

    return counts


# ==================================================
# DEFAULT CONFIGURATION
# ==================================================

DATASET_CONFIG = DatasetConfig()


# ==================================================
# DISTRIBUTION UTILITIES
# ==================================================

def get_category_counts(
    config: DatasetConfig = DATASET_CONFIG,
    total_records: int | None = None,
) -> dict[str, int]:

    total = (
        config.total_records
        if total_records is None
        else total_records
    )

    return allocate_records(
        total,
        config.category_weights,
    )


def get_split_counts(
    config: DatasetConfig = DATASET_CONFIG,
    total_records: int | None = None,
) -> dict[str, int]:

    total = (
        config.total_records
        if total_records is None
        else total_records
    )

    if total < 0:
        raise ValueError(
            "Total records cannot be negative."
        )

    train_count = int(
        total * config.train_ratio
    )

    validation_count = int(
        total * config.validation_ratio
    )

    test_count = (
        total
        - train_count
        - validation_count
    )

    return {
        "train": train_count,
        "validation": validation_count,
        "test": test_count,
    }


def get_narration_probabilities(
    config: DatasetConfig = DATASET_CONFIG,
) -> dict[str, float]:

    return {
        "merchant_and_context":
            config.merchant_and_context_probability,

        "merchant_only":
            config.merchant_only_probability,

        "context_only":
            config.context_only_probability,

        "ambiguous":
            config.ambiguous_narration_probability,
    }


def create_dataset_directories():

    for directory in (
        RAW_DATA_DIR,
        SYNTHETIC_DATA_DIR,
        PROCESSED_DATA_DIR,
        EVALUATION_DATA_DIR,
        DOCS_DIR,
    ):

        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

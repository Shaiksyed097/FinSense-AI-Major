"""Synthetic transaction metadata generation."""

from datetime import datetime, time, timedelta
from decimal import Decimal

from backend.config.dataset_config import DATASET_CONFIG


def generate_transaction_id(index):
    if index < 1:
        raise ValueError("Index must be positive")

    return f"TXN{index:09d}"


def generate_account_id(rng, config=DATASET_CONFIG):
    index = rng.randint(1, config.number_of_accounts)
    return f"ACC{index:05d}"


def generate_transaction_date(rng, config=DATASET_CONFIG):
    days = (config.end_date - config.start_date).days

    selected_date = config.start_date + timedelta(
        days=rng.randint(0, days)
    )

    selected_time = time(
        hour=rng.randint(0, 23),
        minute=rng.randint(0, 59),
        second=rng.randint(0, 59),
    )

    return datetime.combine(
        selected_date,
        selected_time,
    )


def generate_reference(rng):
    return str(rng.randint(
        100000000000,
        999999999999,
    ))


def generate_amount(merchant, rng):
    minimum = merchant.min_amount * 100
    maximum = merchant.max_amount * 100

    # Illustrative right-skewed amount distribution.
    value = rng.betavariate(1.2, 3.5)

    paise = minimum + int(
        (maximum - minimum) * value
    )

    return (
        Decimal(paise) / Decimal(100)
    ).quantize(Decimal("0.01"))

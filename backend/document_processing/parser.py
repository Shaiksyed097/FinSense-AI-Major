"""Map and validate extracted bank statement rows."""

import re
from decimal import Decimal, InvalidOperation

import pandas as pd


ALIASES = {
    "transaction_date": [
        "date", "transaction date", "txn date",
        "transaction_date", "posting date",
    ],
    "transaction_text": [
        "description", "narration", "particulars",
        "transaction details", "remarks",
        "transaction_text", "details",
    ],
    "debit": [
        "debit", "withdrawal", "withdrawals",
        "debit amount", "withdrawal amount",
        "withdrawal amt",
    ],
    "credit": [
        "credit", "deposit", "deposits",
        "credit amount", "deposit amount",
        "deposit amt",
    ],
    "amount": [
        "amount", "transaction amount",
        "txn amount",
    ],
    "transaction_type": [
        "transaction type", "type", "dr cr",
        "debit credit", "transaction_type",
        "direction",
    ],
}


def normalize_header(value):

    value = str(value).casefold()

    value = re.sub(
        r"[^a-z0-9]+", " ", value
    )

    return value.strip()


def map_columns(df):

    mapping = {}

    for field, aliases in ALIASES.items():

        normalized_aliases = {
            normalize_header(alias)
            for alias in aliases
        }

        matches = [
            column for column in df.columns
            if normalize_header(column)
            in normalized_aliases
        ]

        if len(matches) > 1:
            raise ValueError(
                f"Ambiguous columns for {field}: {matches}"
            )

        if matches:
            mapping[field] = matches[0]

    for required in [
        "transaction_date",
        "transaction_text",
    ]:

        if required not in mapping:
            raise ValueError(
                f"Missing required column: {required}"
            )

    split_amounts = (
        "debit" in mapping and
        "credit" in mapping
    )

    combined_amount = (
        "amount" in mapping and
        "transaction_type" in mapping
    )

    if not split_amounts and not combined_amount:
        raise ValueError(
            "Require debit and credit columns, "
            "or amount and transaction type columns"
        )

    return mapping


def parse_amount(value):

    if pd.isna(value):
        return Decimal("0")

    text = str(value).strip()

    if text in {"", "-", "--"}:
        return Decimal("0")

    text = re.sub(
        r"^(?:INR|Rs\.?|₹)\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = text.replace(",", "").strip()

    try:
        amount = Decimal(text)

    except InvalidOperation:
        raise ValueError("Invalid monetary amount")

    if not amount.is_finite() or amount < 0:
        raise ValueError("Invalid monetary amount")

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("More than two decimal places")

    return amount


def parse_date(value):

    if pd.isna(value):
        raise ValueError("Missing date")

    text = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d-%b-%Y",
        "%d %b %Y",
    ]

    for fmt in formats:

        try:
            return pd.to_datetime(
                text,
                format=fmt,
                errors="raise",
            ).strftime("%Y-%m-%d")

        except (ValueError, TypeError):
            continue

    raise ValueError("Unsupported transaction date")


def parse_transactions(df):

    mapping = map_columns(df)

    valid = []
    rejected = []

    for position, (_, row) in enumerate(
        df.iterrows(), 1
    ):

        try:

            date = parse_date(
                row[mapping["transaction_date"]]
            )

            raw_text = row[
                mapping["transaction_text"]
            ]

            if pd.isna(raw_text):
                raise ValueError("Missing narration")

            text = str(raw_text).strip()

            if not text or len(text) > 2000:
                raise ValueError("Invalid narration")

            if "debit" in mapping and "credit" in mapping:

                debit = parse_amount(
                    row[mapping["debit"]]
                )

                credit = parse_amount(
                    row[mapping["credit"]]
                )

                if debit > 0 and credit > 0:
                    raise ValueError(
                        "Both debit and credit are positive"
                    )

                if debit == 0 and credit == 0:
                    raise ValueError(
                        "Zero transaction amount"
                    )

                direction = (
                    "DEBIT" if debit > 0
                    else "CREDIT"
                )

                amount = max(debit, credit)

            else:

                amount = parse_amount(
                    row[mapping["amount"]]
                )

                direction = str(
                    row[mapping["transaction_type"]]
                ).strip().upper()

                direction = {
                    "DR": "DEBIT",
                    "CR": "CREDIT",
                    "D": "DEBIT",
                    "C": "CREDIT",
                }.get(direction, direction)

                if direction not in {"DEBIT", "CREDIT"}:
                    raise ValueError(
                        "Unknown transaction direction"
                    )

                if amount <= 0:
                    raise ValueError(
                        "Zero transaction amount"
                    )

            valid.append({
                "source_row": position,
                "transaction_date": date,
                "transaction_text": text,
                "amount": float(amount),
                "currency": "INR",
                "transaction_type": direction,
            })

        except (ValueError, TypeError, ArithmeticError) as exc:

            rejected.append({
                "source_row": position,
                "reason": str(exc),
            })

    return {
        "column_mapping": mapping,
        "transactions": valid,
        "rejected_rows": rejected,
        "total_rows": len(df),
        "valid_rows": len(valid),
        "invalid_rows": len(rejected),
    }

"""End-to-end statement ingestion and classification."""

from uuid import uuid4

from backend.document_processing.extractor import (
    extract_statement,
)

from backend.document_processing.parser import (
    parse_transactions,
)

from backend.classification.predictor import (
    predict_transaction,
)

from backend.config.categories import (
    is_valid_direction,
)


def process_statement(
    content,
    filename,
    account_id,
    mode="svm",
):

    if mode not in {"svm", "distilbert", "hybrid"}:
        raise ValueError("Unsupported prediction mode")

    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("Account ID required")

    extracted = extract_statement(
        content,
        filename,
    )

    parsed = parse_transactions(
        extracted["dataframe"]
    )

    transactions = []

    review_count = 0

    for row in parsed["transactions"]:

        prediction = predict_transaction(
            row["transaction_text"],
            mode=mode,
        )

        category = prediction["category"]

        status = prediction["status"]

        reasons = list(
            prediction.get("review_reasons", [])
        )

        merchant_matches = prediction.get(
            "nlp", {}
        ).get("merchant_matches", [])

        merchant_groups = {
            group
            for match in merchant_matches
            for group in match["merchant_groups"]
        }

        merchant = (
            next(iter(merchant_groups))
            if len(merchant_groups) == 1
            else None
        )

        if category != "Unknown":

            if not is_valid_direction(
                category,
                row["transaction_type"],
            ):

                category = "Unknown"

                status = "NEEDS_REVIEW"

                reasons.append(
                    "CATEGORY_DIRECTION_CONFLICT"
                )

        if status == "NEEDS_REVIEW":
            review_count += 1

        transactions.append({
            **row,
            "transaction_id": str(uuid4()),
            "account_id": account_id,
            "merchant": merchant,
            "category": category,
            "suggested_category": prediction.get(
                "suggested_category"
            ),
            "confidence": prediction.get(
                "confidence"
            ),
            "classification_status": status,
            "review_reasons": reasons,
            "prediction_mode": mode,
        })

    return {
        "status": (
            "PROCESSED"
            if transactions else "NO_VALID_ROWS"
        ),
        "filename": filename,
        "format": extracted["format"],
        "total_rows": parsed["total_rows"],
        "valid_rows": parsed["valid_rows"],
        "invalid_rows": parsed["invalid_rows"],
        "classified_rows": (
            len(transactions) - review_count
        ),
        "review_rows": review_count,
        "column_mapping": parsed["column_mapping"],
        "warnings": extracted["warnings"],
        "transactions": transactions,
        "rejected_rows": parsed["rejected_rows"],
    }

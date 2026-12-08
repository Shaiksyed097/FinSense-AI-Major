"""Manual classification correction and review history."""

from sqlalchemy import select

from backend.database.models import ClassificationReview

from backend.database.repositories.transactions import (
    get_owned_transaction,
)

from backend.database.repositories.audit import record_audit

from backend.config.categories import is_valid_direction


class ClassificationReviewError(Exception):
    pass


def review_transaction(
    session,
    user_id,
    transaction_id,
    request,
):

    transaction = get_owned_transaction(
        session,
        user_id,
        transaction_id,
    )

    if not is_valid_direction(
        request.category,
        transaction.transaction_type,
    ):
        raise ClassificationReviewError(
            "Category conflicts with transaction direction"
        )

    old_category = transaction.category

    try:

        review = ClassificationReview(
            transaction_id=transaction.id,
            reviewed_by=user_id,
            old_category=old_category,
            new_category=request.category,
            reason=request.reason,
        )

        session.add(review)

        transaction.category = request.category

        transaction.classification_status = (
            "MANUALLY_REVIEWED"
        )

        session.flush()

        record_audit(
            session,
            action="CLASSIFICATION_REVIEWED",
            user_id=user_id,
            entity_type="TRANSACTION",
            entity_id=transaction.id,
            details={
                "old_category": old_category,
                "new_category": request.category,
                "review_id": review.id,
            },
        )

        session.commit()

    except Exception:
        session.rollback()
        raise

    return {
        "status": "MANUALLY_REVIEWED",
        "transaction_id": transaction.id,
        "review_id": review.id,
        "old_category": old_category,
        "new_category": transaction.category,
        "suggested_category": transaction.suggested_category,
        "original_model_confidence": transaction.confidence,
    }


def get_review_history(
    session,
    user_id,
    transaction_id,
):

    get_owned_transaction(
        session,
        user_id,
        transaction_id,
    )

    statement = (
        select(ClassificationReview)
        .where(
            ClassificationReview.transaction_id
            == transaction_id
        )
        .order_by(
            ClassificationReview.reviewed_at.desc(),
            ClassificationReview.id,
        )
    )

    return [
        {
            "review_id": review.id,
            "old_category": review.old_category,
            "new_category": review.new_category,
            "reason": review.reason,
            "reviewed_at": review.reviewed_at.isoformat(),
        }
        for review in session.scalars(statement).all()
    ]

"""NLP classification and explainability endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from backend.database.models import User

from backend.api.dependencies.auth import get_current_user

from backend.api.schemas.nlp import (
    NLPRequest,
    PredictionRequest,
    ExplanationRequest,
)

from backend.nlp.pipeline import process_transaction

from backend.classification.predictor import predict_transaction

from backend.explainability.explainer import explain_transaction


router = APIRouter(
    prefix="/nlp",
    tags=["NLP and Explainability"],
)


@router.post("/preprocess")
def preprocess(
    request: NLPRequest,
    user: User = Depends(get_current_user),
):

    return process_transaction(
        request.transaction_text,
        payment_note=request.payment_note,
    )


@router.post("/predict")
def predict(
    request: PredictionRequest,
    user: User = Depends(get_current_user),
):

    return predict_transaction(
        request.transaction_text,
        mode=request.mode,
        payment_note=request.payment_note,
    )


@router.post("/explain")
def explain(
    request: ExplanationRequest,
    user: User = Depends(get_current_user),
):

    try:

        return explain_transaction(
            request.transaction_text,
            top_k=request.top_k,
            payment_note=request.payment_note,
        )

    except ValueError:

        raise HTTPException(
            status_code=422,
            detail="Unable to explain supplied transaction",
        ) from None

"""Centralized spelling correction REST endpoint."""

import os

from fastapi import Depends
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

from backend.database.models import User
from backend.api.dependencies.auth import get_current_user

from backend.nlp.spell_corrector import correct_text
from backend.nlp.grounded_spell import correct_with_llm

from dotenv import load_dotenv
from groq import Groq

from backend.api.routers.nlp import router


class SpellingRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        min_length=1,
        max_length=500,
    )

    mode: Literal["financial", "general"] = "financial"

    allow_external: bool = False


@router.post("/spellcheck")
def spellcheck(
    request: SpellingRequest,
    user: User = Depends(get_current_user),
):

    original = request.text

    if request.allow_external:

        load_dotenv()

        api_key = os.getenv("GROQ_API_KEY")

        if api_key:

            try:

                client = Groq(
                    api_key=api_key,
                    timeout=10,
                    max_retries=0,
                )

                result = correct_with_llm(
                    original,
                    client,
                )

                if result["status"] != "REJECTED_UNSAFE_CHANGE":

                    return {
                        "original_text": original,
                        "corrected_text": result["corrected_text"],
                        "was_corrected": result["was_corrected"],
                        "engine": "VOCABULARY_GROUNDED_LLM",
                        "status": result["status"],
                    }

                return {
                    "original_text": original,
                    "corrected_text": original,
                    "was_corrected": False,
                    "engine": "SAFETY_VALIDATION",
                    "status": "REJECTED_UNSAFE_CHANGE",
                }

            except Exception:

                pass

    result = correct_text(
        original,
        mode=request.mode,
    )

    return {
        "original_text": original,
        "corrected_text": result["corrected_text"],
        "was_corrected": result["was_corrected"],
        "engine": "LOCAL_SPELLCHECK",
        "status": (
            "LOCAL_FALLBACK"
            if request.allow_external
            else "LOCAL_CORRECTION"
        ),
    }

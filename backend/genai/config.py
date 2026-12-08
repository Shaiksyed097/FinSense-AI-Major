"""Centralized GenAI configuration."""

from pathlib import Path
from functools import lru_cache
import os

from dotenv import load_dotenv
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    model_validator,
)

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(
    ROOT / ".env",
    encoding="utf-8-sig",
    override=False,
)


class GenAISettings(BaseModel):

    model_config = ConfigDict(frozen=True)

    enabled: bool = True

    gemini_api_key: SecretStr = SecretStr("")
    groq_api_key: SecretStr = SecretStr("")
    openrouter_api_key: SecretStr = SecretStr("")

    gemini_model: str = "gemini-3.8-flash"
    groq_model: str = "openai/gpt-oss-20b"
    openrouter_model: str = (
        "mistralai/mistral-small-3.1-24b-instruct"
    )

    primary_provider: str = "groq"

    provider_order: tuple[str, ...] = (
        "groq",
        "openrouter",
    )

    temperature: float = Field(0.1, ge=0, le=1)

    max_output_tokens: int = Field(
        1500, ge=100, le=4096
    )

    max_input_tokens: int = Field(
        6000, ge=500, le=32000
    )

    timeout_seconds: int = Field(
        30, ge=5, le=120
    )

    max_schema_retries: int = Field(
        2, ge=0, le=3
    )

    @model_validator(mode="after")
    def validate_providers(self):

        supported = {
            "gemini", "groq", "openrouter"
        }

        if not self.provider_order:
            raise ValueError("Empty provider order")

        if not set(self.provider_order) <= supported:
            raise ValueError("Unsupported provider")

        if len(set(self.provider_order)) != len(
            self.provider_order
        ):
            raise ValueError("Duplicate providers")

        if self.primary_provider not in self.provider_order:
            raise ValueError("Invalid primary provider")

        return self

    def get_key(self, provider):

        return getattr(
            self, f"{provider}_api_key"
        ).get_secret_value()

    def get_model(self, provider):

        return getattr(self, f"{provider}_model")

    def available_providers(self):

        ordered = [
            self.primary_provider,
            *[
                provider
                for provider in self.provider_order
                if provider != self.primary_provider
            ],
        ]

        return [
            provider
            for provider in ordered
            if self.get_key(provider).strip()
        ]


@lru_cache(maxsize=1)
def get_settings():

    return GenAISettings(

        enabled=os.getenv("GENAI_ENABLED", "true"),

        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),

        gemini_model=os.getenv(
            "GEMINI_MODEL", "gemini-3.8-flash"
        ),

        groq_model=os.getenv(
            "GROQ_MODEL", "openai/gpt-oss-20b"
        ),

        openrouter_model=os.getenv(
            "OPENROUTER_MODEL",
            "mistralai/mistral-small-3.1-24b-instruct",
        ),

        primary_provider=os.getenv(
            "GENAI_PRIMARY_PROVIDER", "groq"
        ),

        provider_order=tuple(
            item.strip().lower()
            for item in os.getenv(
                "GENAI_PROVIDER_ORDER",
                "groq,openrouter",
            ).split(",")
            if item.strip()
        ),

        temperature=os.getenv(
            "GENAI_TEMPERATURE", "0.1"
        ),

        max_output_tokens=os.getenv(
            "GENAI_MAX_OUTPUT_TOKENS", "1500"
        ),

        max_input_tokens=os.getenv(
            "GENAI_MAX_INPUT_TOKENS", "6000"
        ),

        timeout_seconds=os.getenv(
            "GENAI_TIMEOUT_SECONDS", "30"
        ),

        max_schema_retries=os.getenv(
            "GENAI_MAX_SCHEMA_RETRIES", "2"
        ),
    )

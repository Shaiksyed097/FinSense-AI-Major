"""Multi-provider LLM gateway."""

import time

from backend.genai.token_manager import (
    estimate_request_tokens,
)

from backend.genai.config import get_settings
from backend.genai.schemas import ProviderResult


def generate_response(
    provider,
    system_prompt,
    user_prompt,
    settings=None,
):

    settings = settings or get_settings()

    if not settings.enabled:
        raise RuntimeError("GenAI is disabled")

    if provider not in settings.available_providers():
        raise ValueError("Provider unavailable")

    # Estimated input-token guard.
    # Provider tokenization may differ.
    input_size = estimate_request_tokens(
        system_prompt,
        user_prompt,
    )

    if input_size > settings.max_input_tokens:
        raise ValueError("Input size limit exceeded")

    key = settings.get_key(provider)

    model = settings.get_model(provider)

    start = time.perf_counter()

    input_tokens = None
    output_tokens = None
    total_tokens = None

    if provider == "groq":

        from groq import Groq

        with Groq(
            api_key=key,
            timeout=settings.timeout_seconds,
            max_retries=0,
        ) as client:

            response = client.chat.completions.create(

                model=model,

                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ],

                temperature=settings.temperature,

                max_completion_tokens=(
                    settings.max_output_tokens
                ),

                response_format={
                    "type": "json_object"
                },
            )

        content = response.choices[0].message.content

        usage = response.usage

        if usage:

            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            total_tokens = usage.total_tokens

    elif provider == "openrouter":

        from openai import OpenAI

        with OpenAI(
            api_key=key,
            base_url="https://openrouter.ai/api/v1",
            timeout=settings.timeout_seconds,
            max_retries=0,
        ) as client:

            response = client.chat.completions.create(

                model=model,

                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ],

                temperature=settings.temperature,

                max_tokens=settings.max_output_tokens,

                response_format={
                    "type": "json_object"
                },
            )

        content = response.choices[0].message.content

        usage = response.usage

        if usage:

            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            total_tokens = usage.total_tokens

    elif provider == "gemini":

        from google import genai
        from google.genai import types

        client = genai.Client(

            api_key=key,

            http_options=types.HttpOptions(
                timeout=settings.timeout_seconds * 1000,
                retry_options=types.HttpRetryOptions(
                    attempts=1
                ),
            ),
        )

        try:

            response = client.models.generate_content(

                model=model,

                contents=user_prompt,

                config=types.GenerateContentConfig(

                    system_instruction=system_prompt,

                    temperature=settings.temperature,

                    max_output_tokens=(
                        settings.max_output_tokens
                    ),

                    response_mime_type="application/json",
                ),
            )

            content = response.text

            usage = response.usage_metadata

            if usage:

                input_tokens = usage.prompt_token_count
                output_tokens = usage.candidates_token_count
                total_tokens = usage.total_token_count

        finally:
            client.close()

    else:

        raise ValueError("Unsupported provider")

    if not content or not content.strip():

        raise ValueError("Empty provider response")

    return ProviderResult(

        provider=provider,

        model=model,

        content=content,

        latency_seconds=round(
            time.perf_counter() - start, 3
        ),

        input_tokens=input_tokens,

        output_tokens=output_tokens,

        total_tokens=total_tokens,
    )

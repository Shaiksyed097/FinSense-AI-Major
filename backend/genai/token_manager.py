"""Estimated input token accounting."""

from functools import lru_cache

import tiktoken


@lru_cache(maxsize=1)
def get_encoder():

    return tiktoken.get_encoding("cl100k_base")


def estimate_tokens(text):

    encoder = get_encoder()

    return len(
        encoder.encode(
            text,
            disallowed_special=(),
        )
    )


def estimate_request_tokens(
    system_prompt,
    user_prompt,
):

    # Additional allowance for message framing.
    return (
        estimate_tokens(system_prompt)
        + estimate_tokens(user_prompt)
        + 64
    )

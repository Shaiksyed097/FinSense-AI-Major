"""Reusable contextual spelling correction component."""

import streamlit as st

from frontend.api_client import APIError


def autocorrect_input(
    client,
    text,
    mode="financial",
    allow_external=False,
):

    if not text or not text.strip():
        return text

    try:

        with st.spinner("Checking spelling and context..."):

            result = client.spellcheck(
                text,
                mode=mode,
                allow_external=allow_external,
            )

        corrected = result["corrected_text"]

        if result.get("was_corrected"):

            st.success(
                f"Autocorrected: {corrected}"
            )

            with st.expander("Original input"):

                st.write(text)

                st.caption(
                    f"Engine: {result.get('engine')}"
                )

        elif result.get("status") == "LOCAL_FALLBACK":

            st.warning(
                "Contextual AI unavailable. "
                "Local spelling correction was used."
            )

        return corrected

    except APIError:

        st.warning(
            "Spelling service unavailable. "
            "Original input preserved."
        )

        return text

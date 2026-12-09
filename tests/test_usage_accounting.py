"""Provider response accounting regression tests."""

from backend.genai.usage_store import UsageStore


def test_provider_response_accounting(tmp_path):

    store = UsageStore(tmp_path / "usage.db")

    base = {
        "provider": "groq",
        "model": "test-model",
        "input_tokens": 100,
        "output_tokens": 50,
        "total_tokens": 150,
        "latency_seconds": 0.1,
    }

    store.record(
        "user-a",
        "request-1",
        {
            **base,
            "status": "RESPONSE_RECEIVED",
        },
    )

    store.record(
        "user-a",
        "request-2",
        {
            "provider": "groq",
            "model": "test-model",
            "status": "PROVIDER_FAILED",
        },
    )

    store.record(
        "user-b",
        "request-3",
        {
            **base,
            "status": "RESPONSE_RECEIVED",
        },
    )

    result = store.daily_summary("user-a")

    assert result["attempts"] == 2

    assert result["successful_attempts"] == 1

    assert result["provider_response_attempts"] == 1

    assert result["failed_provider_attempts"] == 1

    assert result["total_tokens"] == 150

    assert result["unknown_usage_attempts"] == 1

    global_result = store.daily_summary()

    assert global_result["attempts"] == 3

    assert global_result["total_tokens"] == 300

    assert global_result["provider_response_attempts"] == 2

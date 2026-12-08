"""Tests for persistent GenAI usage accounting."""

from backend.genai.usage_store import UsageStore


def make_trace(status="SUCCESS", tokens=150):

    return {

        "provider": "groq",

        "model": "mock-model",

        "input_tokens": 100 if tokens is not None else None,

        "output_tokens": 50 if tokens is not None else None,

        "total_tokens": tokens,

        "latency_seconds": 0.1,

        "status": status,
    }


def test_usage_persistence(tmp_path):

    path = tmp_path / "usage.db"

    store = UsageStore(path)

    store.record(
        "user-1",
        "request-1",
        make_trace(),
    )

    reopened = UsageStore(path)

    result = reopened.daily_summary("user-1")

    assert result["attempts"] == 1

    assert result["total_tokens"] == 150


def test_user_usage_isolation(tmp_path):

    store = UsageStore(
        tmp_path / "usage.db"
    )

    store.record(
        "user-1",
        "request-1",
        make_trace(),
    )

    store.record(
        "user-2",
        "request-2",
        make_trace(),
    )

    assert store.daily_summary(
        "user-1"
    )["total_tokens"] == 150

    assert store.daily_summary(
        "user-2"
    )["total_tokens"] == 150

    assert store.daily_summary()[
        "total_tokens"
    ] == 300


def test_failed_validation_usage(tmp_path):

    store = UsageStore(
        tmp_path / "usage.db"
    )

    store.record(
        "user-1",
        "request-1",
        make_trace("VALIDATION_FAILED"),
    )

    store.record(
        "user-1",
        "request-1",
        make_trace("SUCCESS"),
    )

    result = store.daily_summary("user-1")

    assert result["attempts"] == 2

    assert result["successful_attempts"] == 1

    assert result["total_tokens"] == 300


def test_unknown_provider_usage(tmp_path):

    store = UsageStore(
        tmp_path / "usage.db"
    )

    store.record(
        "user-1",
        "request-1",
        make_trace("PROVIDER_FAILED", None),
    )

    result = store.daily_summary("user-1")

    assert result["unknown_usage_attempts"] == 1

    assert result["attempts"] == 1


def test_empty_usage_ledger(tmp_path):

    store = UsageStore(
        tmp_path / "usage.db"
    )

    result = store.daily_summary()

    assert result["attempts"] == 0

    assert result["total_tokens"] == 0

    assert result["successful_attempts"] == 0

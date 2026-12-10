"""Authentication rate limiting regression tests."""

import pytest
from fastapi import HTTPException

from backend.auth import rate_limiter
from backend.auth.rate_limiter import SlidingWindowLimiter


def test_requests_within_limit():
    limiter = SlidingWindowLimiter(limit=3)

    for _ in range(3):
        limiter.check("client-a")


def test_limit_exceeded():
    limiter = SlidingWindowLimiter(limit=2)

    limiter.check("client-a")
    limiter.check("client-a")

    with pytest.raises(HTTPException) as exc:
        limiter.check("client-a")

    assert exc.value.status_code == 429
    assert int(exc.value.headers["Retry-After"]) >= 1


def test_clients_are_isolated():
    limiter = SlidingWindowLimiter(limit=1)

    limiter.check("client-a")
    limiter.check("client-b")

    with pytest.raises(HTTPException):
        limiter.check("client-a")


def test_window_expiration(monkeypatch):
    now = [100.0]

    monkeypatch.setattr(
        rate_limiter,
        "monotonic",
        lambda: now[0],
    )

    limiter = SlidingWindowLimiter(
        limit=1,
        window_seconds=60,
    )

    limiter.check("client-a")

    with pytest.raises(HTTPException):
        limiter.check("client-a")

    now[0] += 61
    limiter.check("client-a")


def test_client_storage_is_bounded():
    limiter = SlidingWindowLimiter(
        limit=1,
        max_clients=2,
    )

    limiter.check("client-a")
    limiter.check("client-b")

    with pytest.raises(HTTPException) as exc:
        limiter.check("client-c")

    assert exc.value.status_code == 429
    assert len(limiter.clients) == 2


def test_expired_clients_are_removed(monkeypatch):
    now = [100.0]

    monkeypatch.setattr(
        rate_limiter,
        "monotonic",
        lambda: now[0],
    )

    limiter = SlidingWindowLimiter(
        limit=1,
        max_clients=1,
    )

    limiter.check("client-a")
    now[0] += 61
    limiter.check("client-b")

    assert "client-a" not in limiter.clients
    assert len(limiter.clients) == 1

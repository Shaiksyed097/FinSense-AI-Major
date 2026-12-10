


import pytest

from backend.auth import rate_limiter


@pytest.fixture(autouse=True)
def isolate_auth_rate_limiters(monkeypatch):
    """Prevent authentication counters leaking between tests."""

    monkeypatch.setattr(
        rate_limiter,
        "login_limiter",
        rate_limiter.SlidingWindowLimiter(limit=20),
    )

    monkeypatch.setattr(
        rate_limiter,
        "registration_limiter",
        rate_limiter.SlidingWindowLimiter(limit=10),
    )

"""Bounded, process-local authentication rate limiting."""

from collections import OrderedDict, deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request


class SlidingWindowLimiter:

    def __init__(self, limit, window_seconds=60, max_clients=10000):
        self.limit = limit
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self.clients = OrderedDict()
        self.lock = Lock()

    def check(self, client):
        now = monotonic()
        cutoff = now - self.window_seconds

        with self.lock:

            while self.clients:
                oldest = next(iter(self.clients))
                timestamps = self.clients[oldest]

                if timestamps[-1] > cutoff:
                    break

                self.clients.popitem(last=False)

            if client not in self.clients:
                if len(self.clients) >= self.max_clients:
                    raise HTTPException(
                        status_code=429,
                        detail="Too many authentication requests",
                        headers={
                            "Retry-After": str(self.window_seconds)
                        },
                    )

                self.clients[client] = deque()

            timestamps = self.clients[client]

            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self.limit:
                retry_after = max(
                    1,
                    ceil(
                        timestamps[0]
                        + self.window_seconds
                        - now
                    ),
                )

                raise HTTPException(
                    status_code=429,
                    detail="Too many authentication requests",
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)
            self.clients.move_to_end(client)


login_limiter = SlidingWindowLimiter(limit=20)
registration_limiter = SlidingWindowLimiter(limit=10)


def client_identity(request: Request):
    return request.client.host if request.client else "unknown"


def limit_login(request: Request):
    login_limiter.check(client_identity(request))


def limit_registration(request: Request):
    registration_limiter.check(client_identity(request))

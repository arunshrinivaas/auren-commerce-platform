"""Shared sliding-window in-memory rate limiter for sensitive public endpoints."""

import time
from collections import defaultdict, deque


class RateLimitExceededError(Exception):
    """Raised when a caller exceeds the configured request rate."""


_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(key: str, *, max_requests: int, window_seconds: int = 60) -> None:
    """Enforce a sliding-window rate limit for the given key."""
    now = time.monotonic()
    bucket = _BUCKETS[key]
    cutoff = now - window_seconds
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= max_requests:
        raise RateLimitExceededError("Too many requests. Please wait before trying again.")
    bucket.append(now)


def reset_rate_limits() -> None:
    """Clear all rate limit buckets (for tests)."""
    _BUCKETS.clear()

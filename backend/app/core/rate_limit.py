import math
import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.config import settings
from app.core.exceptions import RateLimitError


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by (action, client_ip)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(
        self,
        action: str,
        client_ip: str,
        *,
        limit: int | None = None,
        window_seconds: int | None = None,
    ) -> None:
        if not settings.AUTH_RATE_LIMIT_ENABLED:
            return
        max_requests = limit if limit is not None else settings.AUTH_RATE_LIMIT_REQUESTS
        window = (
            window_seconds
            if window_seconds is not None
            else settings.AUTH_RATE_LIMIT_WINDOW_SECONDS
        )
        now = time.monotonic()
        cutoff = now - window
        key = (action, client_ip)
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, math.ceil(bucket[0] + window - now))
                raise RateLimitError(retry_after=retry_after)
            bucket.append(now)


auth_rate_limiter = SlidingWindowRateLimiter()


def extract_client_ip(request: Request) -> str:
    real_ip = request.headers.get("X-Real-IP")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for and forwarded_for.strip():
        return forwarded_for.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def rate_limit_auth(action: str):
    """Return a FastAPI dependency enforcing auth rate limits per client IP and action."""

    def _dependency(request: Request) -> None:
        auth_rate_limiter.check(action, extract_client_ip(request))

    return _dependency

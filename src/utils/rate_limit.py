"""Rate limiting helpers for polite access to APIs and public feeds."""

from __future__ import annotations

import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

P = ParamSpec("P")
R = TypeVar("R")


class RateLimiter:
    """Simple sleep-based limiter that spaces out calls by a minimum interval."""

    def __init__(self, min_interval_seconds: float = 1.0) -> None:
        self.min_interval_seconds = max(0.0, min_interval_seconds)
        self._last_call_at: float | None = None

    def wait(self) -> None:
        """Sleep as needed before the next request."""
        if self._last_call_at is not None:
            elapsed = time.monotonic() - self._last_call_at
            remaining = self.min_interval_seconds - elapsed
            if remaining > 0:
                time.sleep(remaining)

        self._last_call_at = time.monotonic()

    def wrap(self, func: Callable[P, R]) -> Callable[P, R]:
        """Wrap a function so each call respects this rate limiter."""
        @wraps(func)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            self.wait()
            return func(*args, **kwargs)

        return wrapped


def retry_on_failure(
    attempts: int = 3,
    min_wait_seconds: float = 1.0,
    max_wait_seconds: float = 10.0,
    exception_types: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Return a tenacity retry decorator for transient request failures."""
    return retry(
        reraise=True,
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(min=min_wait_seconds, max=max_wait_seconds),
        retry=retry_if_exception_type(exception_types),
    )

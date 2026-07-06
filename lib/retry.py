"""Retry/backoff decorator for flaky GUI interactions.

This makes AA's implicit "retry on error" step configuration explicit,
visible in code, and testable, instead of a checkbox buried in a
recorder action's properties.
"""
from __future__ import annotations

import functools
import logging
import time
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")


def retry(times: int = 3, delay_seconds: float = 2.0, exceptions: tuple = (Exception,)):
    """Retries the decorated function up to `times` attempts, waiting
    `delay_seconds` between each, only catching the given `exceptions`."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exc: Exception | None = None
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exc = exc
                    logger.warning(
                        "Attempt %s/%s failed for %s: %s",
                        attempt, times, func.__name__, exc,
                    )
                    if attempt < times:
                        time.sleep(delay_seconds)
            assert last_exc is not None
            raise last_exc

        return wrapper

    return decorator

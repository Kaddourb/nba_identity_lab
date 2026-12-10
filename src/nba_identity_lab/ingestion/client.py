"""A polite HTTP client around nba_api: throttling between calls, timeouts and retries."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

import requests


class FetchError(RuntimeError):
    """A request kept failing after every retry."""


class NbaStatsClient:
    """Calls nba_api endpoints, waiting ``delay`` seconds between two calls.

    stats.nba.com rate-limits aggressive clients, so every call is spaced out, and failures
    (timeouts, invalid JSON) are retried with an increasing pause.
    """

    def __init__(
        self,
        delay: float = 1.5,
        timeout: float = 30,
        max_retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        self._sleep = sleep
        self._clock = clock
        self._last_call: float | None = None

    def fetch(self, endpoint: Any, params: Mapping[str, str]) -> dict[str, Any]:
        """Return the raw JSON response of ``endpoint(**params)``."""
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            self._throttle()
            try:
                response: dict[str, Any] = endpoint(**params, timeout=self.timeout).get_dict()
                return response
            except (requests.RequestException, ValueError, KeyError) as error:
                last_error = error
                if attempt < self.max_retries:
                    self._sleep(self.delay * 2**attempt)
        raise FetchError(f"{type(last_error).__name__}: {last_error}") from last_error

    def _throttle(self) -> None:
        now = self._clock()
        if self._last_call is not None:
            remaining = self.delay - (now - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._last_call = self._clock()

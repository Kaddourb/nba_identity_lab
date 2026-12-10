import pytest
import requests

from nba_identity_lab.ingestion.client import FetchError, NbaStatsClient


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def make_endpoint(failures: int):
    calls = {"n": 0}

    class Endpoint:
        def __init__(self, **params) -> None:
            calls["n"] += 1
            if calls["n"] <= failures:
                raise requests.Timeout("too slow")
            self.params = params

        def get_dict(self) -> dict:
            return {"params": self.params}

    return Endpoint, calls


def test_calls_are_spaced_by_the_delay() -> None:
    clock = FakeClock()
    client = NbaStatsClient(delay=1.5, sleep=clock.sleep, clock=clock.time)
    endpoint, _ = make_endpoint(failures=0)
    client.fetch(endpoint, {"season": "2025-26"})
    client.fetch(endpoint, {"season": "2025-26"})
    assert clock.sleeps == [1.5]


def test_failures_are_retried_then_succeed() -> None:
    clock = FakeClock()
    client = NbaStatsClient(delay=1.0, max_retries=3, sleep=clock.sleep, clock=clock.time)
    endpoint, calls = make_endpoint(failures=2)
    result = client.fetch(endpoint, {"season": "2025-26"})
    assert calls["n"] == 3
    assert result["params"]["season"] == "2025-26"
    assert result["params"]["timeout"] == client.timeout


def test_persistent_failure_raises_fetch_error() -> None:
    clock = FakeClock()
    client = NbaStatsClient(delay=0, max_retries=2, sleep=clock.sleep, clock=clock.time)
    endpoint, calls = make_endpoint(failures=10)
    with pytest.raises(FetchError, match="Timeout"):
        client.fetch(endpoint, {})
    assert calls["n"] == 2

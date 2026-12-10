from datetime import date

from nba_identity_lab.ingestion.catalog import CATALOG_BY_NAME
from nba_identity_lab.ingestion.client import FetchError
from nba_identity_lab.ingestion.raw_store import RawStore
from nba_identity_lab.ingestion.runner import ingest
from tests.helpers import team_base_response

TEAM_BASE = [CATALOG_BY_NAME["team_base"]]
PLAY_TYPES = [CATALOG_BY_NAME["play_types"]]


class FakeClient:
    def __init__(self, fail: bool = False) -> None:
        self.calls: list[dict] = []
        self.fail = fail

    def fetch(self, endpoint, params):
        self.calls.append(dict(params))
        if self.fail:
            raise FetchError("boom")
        return team_base_response()


def run(store, client, today, seasons=("2025-26", "2026-27"), datasets=TEAM_BASE, refresh=False):
    return ingest(
        seasons,
        store,
        client,  # type: ignore[arg-type]
        today=today,
        current="2026-27",
        datasets=datasets,
        refresh=refresh,
        log=lambda _: None,
    )


def test_completed_seasons_are_fetched_once_current_season_daily(tmp_path) -> None:
    store = RawStore(tmp_path, "Regular Season")
    client = FakeClient()

    first = run(store, client, date(2026, 12, 10))
    assert len(first.fetched) == 2

    same_day = run(store, client, date(2026, 12, 10))
    assert same_day.fetched == [] and len(same_day.skipped) == 2

    next_day = run(store, client, date(2026, 12, 11))
    assert next_day.fetched == ["2026-27 team_base"]
    assert store.snapshot_dates("2026-27", "team_base", "all") == [
        date(2026, 12, 10),
        date(2026, 12, 11),
    ]


def test_request_parameters(tmp_path) -> None:
    client = FakeClient()
    run(RawStore(tmp_path, "Regular Season"), client, date(2026, 12, 10), seasons=["2025-26"])
    assert client.calls == [
        {
            "season": "2025-26",
            "season_type_all_star": "Regular Season",
            "measure_type_detailed_defense": "Base",
            "per_mode_detailed": "Totals",
        }
    ]


def test_variants_are_fetched_and_stored_separately(tmp_path) -> None:
    store = RawStore(tmp_path, "Regular Season")
    report = run(store, FakeClient(), date(2026, 12, 10), seasons=["2025-26"], datasets=PLAY_TYPES)
    assert len(report.fetched) == 22  # 11 play types x offensive/defensive
    assert store.snapshot_dates("2025-26", "play_types", "isolation__offensive")


def test_refresh_refetches_everything(tmp_path) -> None:
    store = RawStore(tmp_path, "Regular Season")
    run(store, FakeClient(), date(2026, 12, 10))
    report = run(store, FakeClient(), date(2026, 12, 10), refresh=True)
    assert len(report.fetched) == 2


def test_failures_are_reported_and_nothing_is_saved(tmp_path) -> None:
    store = RawStore(tmp_path, "Regular Season")
    report = run(store, FakeClient(fail=True), date(2026, 12, 10))
    assert len(report.failed) == 2
    assert store.seasons() == []

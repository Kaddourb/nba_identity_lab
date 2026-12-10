"""Ingestion run: fetch every (season, dataset, variant) that is missing or stale."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from importlib.metadata import version

from nba_identity_lab.ingestion.catalog import CATALOG, DatasetSpec, variant_key
from nba_identity_lab.ingestion.client import FetchError, NbaStatsClient
from nba_identity_lab.ingestion.parse import result_sets
from nba_identity_lab.ingestion.raw_store import RawStore


@dataclass
class IngestReport:
    fetched: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)


def needs_fetch(
    store: RawStore,
    season: str,
    dataset: str,
    variant: str,
    today: date,
    current: str,
    refresh: bool,
) -> bool:
    """Completed seasons are fetched once; the current season once per day."""
    if refresh:
        return True
    dates = store.snapshot_dates(season, dataset, variant)
    if not dates:
        return True
    return season == current and dates[-1] < today


def ingest(
    seasons: Iterable[str],
    store: RawStore,
    client: NbaStatsClient,
    today: date,
    current: str,
    datasets: Iterable[DatasetSpec] = CATALOG,
    refresh: bool = False,
    extra_params: Mapping[str, str] | None = None,
    log: Callable[[str], None] = print,
) -> IngestReport:
    report = IngestReport()
    requests = [
        (season, spec, variant)
        for season in seasons
        for spec in datasets
        for variant in spec.variants
    ]
    total = len(requests)
    for number, (season, spec, variant) in enumerate(requests, start=1):
        vkey = variant_key(variant)
        label = f"{season} {spec.name}" + ("" if vkey == "all" else f" [{vkey}]")
        if not needs_fetch(store, season, spec.name, vkey, today, current, refresh):
            report.skipped.append(label)
            continue
        params = {
            "season": season,
            "season_type_all_star": store.season_type,
            **spec.params,
            **variant,
            **(extra_params or {}),
        }
        try:
            response = client.fetch(spec.endpoint, params)
        except FetchError as error:
            report.failed.append((label, str(error)))
            log(f"[{number}/{total}] {label}: FAILED ({error})")
            continue
        rows = len(result_sets(response)[0]["rowSet"])
        meta = {
            "dataset": spec.name,
            "endpoint": spec.endpoint.__name__,
            "params": params,
            "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "nba_api_version": version("nba_api"),
            "rows": rows,
        }
        store.save(season, spec.name, vkey, today, response, meta)
        report.fetched.append(label)
        log(f"[{number}/{total}] {label}: {rows} rows")
    return report

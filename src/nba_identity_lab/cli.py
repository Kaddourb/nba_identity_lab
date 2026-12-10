"""Command-line interface: ``nba-identity-lab <command>``.

Commands, usually run in this order:

* ``ingest``: download missing or stale data from stats.nba.com into ``data/raw``.
* ``build``: rebuild the DuckDB warehouse ``data/warehouse.duckdb`` from the raw snapshots, then
  compute the team profiles (``marts`` schema) from ``config/methodology.yaml``.
* ``check``: run the data-quality checks (exit code 1 if any check fails).
* ``dictionary``: regenerate ``docs/DATA_DICTIONARY.md``.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date

import duckdb

from nba_identity_lab import __version__
from nba_identity_lab.ingestion.catalog import CATALOG, CATALOG_BY_NAME
from nba_identity_lab.ingestion.client import NbaStatsClient
from nba_identity_lab.ingestion.raw_store import RawStore
from nba_identity_lab.ingestion.runner import ingest
from nba_identity_lab.methodology import load_methodology
from nba_identity_lab.seasons import current_season, season_range
from nba_identity_lab.settings import Paths, find_project_root, load_pipeline_config
from nba_identity_lab.warehouse.build import build_warehouse
from nba_identity_lab.warehouse.checks import run_checks
from nba_identity_lab.warehouse.dictionary import generate_dictionary


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nba-identity-lab", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_ingest = sub.add_parser("ingest", help="download data from stats.nba.com")
    p_ingest.add_argument("--from", dest="first", help="first season (default: config)")
    p_ingest.add_argument("--to", dest="last", help="last season (default: current season)")
    p_ingest.add_argument(
        "--dataset", action="append", choices=sorted(CATALOG_BY_NAME), help="only this dataset"
    )
    p_ingest.add_argument("--refresh", action="store_true", help="re-download existing data")

    sub.add_parser("build", help="rebuild the warehouse and compute the team profiles")
    sub.add_parser("check", help="run data-quality checks")
    sub.add_parser("dictionary", help="regenerate docs/DATA_DICTIONARY.md")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command is None:
        print(f"NBA Identity Lab v{__version__}. Run with --help to see the commands.")
        return 0

    paths = Paths(find_project_root())
    config = load_pipeline_config(paths)
    store = RawStore(paths.raw_dir, config.season_type)
    today = date.today()
    current = current_season(today)
    seasons = season_range(config.first_season, current)

    if args.command == "ingest":
        client = NbaStatsClient(
            delay=config.request_delay_seconds,
            timeout=config.timeout_seconds,
            max_retries=config.max_retries,
        )
        datasets = [CATALOG_BY_NAME[n] for n in args.dataset] if args.dataset else CATALOG
        report = ingest(
            season_range(args.first or config.first_season, args.last or current),
            store,
            client,
            today=today,
            current=current,
            datasets=datasets,
            refresh=args.refresh,
        )
        print(
            f"\nFetched {len(report.fetched)}, already up to date {len(report.skipped)}, "
            f"failed {len(report.failed)}."
        )
        for label, error in report.failed:
            print(f"  FAILED {label}: {error}")
        return 1 if report.failed else 0

    if args.command == "build":
        build = build_warehouse(store, paths.warehouse, load_methodology(paths.methodology))
        for table, rows in build.tables.items():
            print(f"  {table if '.' in table else 'staging.' + table}: {rows} rows")
        if build.missing:
            print(f"No data yet for: {', '.join(build.missing)}")
        print(f"Warehouse written to {paths.warehouse}")
        return 0

    with duckdb.connect(str(paths.warehouse), read_only=True) as con:
        if args.command == "check":
            results = run_checks(con, seasons)
            for status in ("fail", "warn", "ok"):
                for r in (r for r in results if r.status == status):
                    print(f"[{r.status.upper():4}] {r.check:17} {r.table:26} {r.detail}")
            failures = sum(r.status == "fail" for r in results)
            warnings = sum(r.status == "warn" for r in results)
            print(f"\n{len(results)} checks: {failures} failed, {warnings} warnings.")
            return 1 if failures else 0

        if args.command == "dictionary":
            paths.data_dictionary.write_text(generate_dictionary(con, today), encoding="utf-8")
            print(f"Written {paths.data_dictionary}")
            return 0

    return 2  # pragma: no cover - argparse rejects unknown commands


if __name__ == "__main__":
    sys.exit(main())

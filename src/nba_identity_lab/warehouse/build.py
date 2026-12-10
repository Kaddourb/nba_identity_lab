"""Build the DuckDB warehouse from the raw snapshots.

The warehouse is a derived artifact: it is rebuilt from scratch from ``data/raw`` every time,
so it is always consistent with the snapshots and never edited by hand.

* ``raw.<dataset>``: the latest snapshot of every season, columns exactly as returned by NBA.com,
  plus ``season``, ``season_type`` and ``snapshot_date``.
* ``staging.<dataset>``: same rows, ``snake_case`` columns, rank columns removed, light typing.
* ``staging.dim_team``: one row per team and season (id, abbreviation, name).
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd

from nba_identity_lab.engine.marts import build_marts
from nba_identity_lab.ingestion.catalog import CATALOG, DatasetSpec
from nba_identity_lab.ingestion.parse import to_frame
from nba_identity_lab.ingestion.raw_store import RawStore
from nba_identity_lab.methodology import Methodology
from nba_identity_lab.warehouse.derived import (
    DERIVED_TABLE,
    STRUCTURE_TABLE,
    build_derived,
    build_structure,
)

META_COLUMNS = ("season", "season_type", "snapshot_date")

# Per-dataset SQL expressions replacing the plain column copy in staging.
STAGING_OVERRIDES: dict[str, dict[str, str]] = {
    "play_types": {
        "PLAY_TYPE": 'lower("PLAY_TYPE")',
        "TYPE_GROUPING": 'lower("TYPE_GROUPING")',
    },
    "team_game_log": {"GAME_DATE": 'CAST("GAME_DATE" AS DATE)'},
}


@dataclass
class BuildReport:
    tables: dict[str, int] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)


def snake_case(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def load_raw_frame(store: RawStore, spec: DatasetSpec) -> pd.DataFrame | None:
    frames = []
    for snapshot in store.latest_snapshots(spec.name):
        payload = RawStore.load(snapshot.path)
        frame = to_frame(payload["response"])
        if frame.empty:
            continue
        if spec.team_from_variant:
            # TEAM_ID / TEAM_ABBREVIATION describe the player's current team: keep them under
            # explicit names, and set TEAM_ID to the team the request was filtered on.
            frame = frame.rename(
                columns={
                    "TEAM_ID": "PLAYER_CURRENT_TEAM_ID",
                    "TEAM_ABBREVIATION": "PLAYER_CURRENT_TEAM_ABBREVIATION",
                }
            )
            frame.insert(0, "TEAM_ID", int(payload["meta"]["params"][spec.team_from_variant]))
        frame.insert(0, "season", snapshot.season)
        frame.insert(1, "season_type", store.season_type)
        frame.insert(2, "snapshot_date", pd.Timestamp(snapshot.snapshot_date))
        frames.append(frame)
    if not frames:
        return None
    return pd.concat(frames, ignore_index=True)


def staging_select(dataset: str, columns: list[str]) -> str:
    """``SELECT`` list renaming columns to snake_case and dropping ``*_RANK`` columns."""
    overrides = STAGING_OVERRIDES.get(dataset, {})
    parts = []
    used: set[str] = set()
    for column in columns:
        if column.upper().endswith("_RANK"):
            continue
        target = column if column in META_COLUMNS else snake_case(column)
        if target in used:
            raise ValueError(f"{dataset}: two columns map to {target!r}")
        used.add(target)
        expression = overrides.get(column, f'"{column}"')
        parts.append(f'{expression} AS "{target}"')
    return ",\n    ".join(parts)


def build_warehouse(
    store: RawStore, db_path: Path, methodology: Methodology | None = None
) -> BuildReport:
    """Rebuild the warehouse; with a methodology, also compute the engine's ``marts`` tables."""
    report = BuildReport()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_suffix(".building.duckdb")
    tmp_path.unlink(missing_ok=True)

    with duckdb.connect(str(tmp_path)) as con:
        con.execute("CREATE SCHEMA raw")
        con.execute("CREATE SCHEMA staging")
        for spec in CATALOG:
            frame = load_raw_frame(store, spec)
            if frame is None:
                report.missing.append(spec.name)
                continue
            con.register("frame", frame)
            con.execute(f"CREATE TABLE raw.{spec.name} AS SELECT * FROM frame")
            con.unregister("frame")
            select = staging_select(spec.name, list(frame.columns))
            con.execute(
                f"CREATE TABLE staging.{spec.name} AS\nSELECT\n    {select}\n"
                f"FROM raw.{spec.name}\nORDER BY season"
            )
            comment = spec.description.replace("'", "''")  # COMMENT ON takes no parameters
            con.execute(f"COMMENT ON TABLE staging.{spec.name} IS '{comment}'")
            report.tables[spec.name] = len(frame)

        if "team_game_log" in report.tables:
            con.execute(
                """
                CREATE TABLE staging.dim_team AS
                SELECT DISTINCT season, team_id, team_abbreviation, team_name
                FROM staging.team_game_log
                ORDER BY season, team_abbreviation
                """
            )
            con.execute(
                "COMMENT ON TABLE staging.dim_team IS "
                "'One row per team and season: id, abbreviation and name.'"
            )
            report.tables["dim_team"] = con.execute(
                "SELECT count(*) FROM staging.dim_team"
            ).fetchone()[0]  # type: ignore[index]

        derived_rows = build_derived(con, set(report.tables))
        if derived_rows is not None:
            report.tables[DERIVED_TABLE] = derived_rows
        structure_rows = build_structure(con, set(report.tables))
        if structure_rows is not None:
            report.tables[STRUCTURE_TABLE] = structure_rows

        if methodology is not None:
            report.tables.update(build_marts(con, methodology))

    _replace(tmp_path, db_path)  # the previous warehouse is only replaced once the build succeeded
    return report


def _replace(source: Path, target: Path, attempts: int = 10, pause: float = 0.5) -> None:
    """Swap the new warehouse in. On Windows this fails while a reader (e.g. the MCP server)
    has the file open for a moment, so retry briefly."""
    for attempt in range(attempts):
        try:
            source.replace(target)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(pause)

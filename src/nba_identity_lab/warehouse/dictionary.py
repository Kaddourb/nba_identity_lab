"""Generate ``docs/DATA_DICTIONARY.md`` from the staging tables."""

from __future__ import annotations

from datetime import date

import duckdb

from nba_identity_lab.ingestion.catalog import CATALOG_BY_NAME, GRAIN_KEYS

NUMERIC_TYPES = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "DOUBLE", "FLOAT")


def _fmt(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


def generate_dictionary(con: duckdb.DuckDBPyConnection, generated_on: date) -> str:
    tables = [
        row[0]
        for row in con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'staging' ORDER BY table_name"
        ).fetchall()
    ]
    lines = [
        "# Data dictionary",
        "",
        f"Generated automatically on {generated_on.isoformat()} by "
        "`nba-identity-lab dictionary`. Do not edit by hand.",
        "",
        "Source: stats.nba.com via `nba_api`, regular season, season **totals** "
        "(units such as per 100 possessions are applied later by the engine).",
        "Every table also has `season`, `season_type` and `snapshot_date` "
        "(the day the data was downloaded).",
        "",
        "## Tables",
        "",
        "| Table | Grain (one row per) | Seasons | Rows | Description |",
        "|---|---|---|---|---|",
    ]
    sections = []
    for table in tables:
        spec = CATALOG_BY_NAME.get(table)
        grain = ", ".join(GRAIN_KEYS[spec.grain]) if spec else "season, team_id"
        description = spec.description if spec else _table_comment(con, table)
        rows, first, last, n_seasons = con.execute(
            f"SELECT count(*), min(season), max(season), count(DISTINCT season) "
            f"FROM staging.{table}"
        ).fetchone()  # type: ignore[misc]
        lines.append(
            f"| [`{table}`](#{table}) | {grain} | {first} → {last} ({n_seasons}) | {rows} "
            f"| {description} |"
        )
        sections.extend(_table_section(con, table, description, rows))
    return "\n".join(lines + [""] + sections)


def _table_comment(con: duckdb.DuckDBPyConnection, table: str) -> str:
    row = con.execute(
        "SELECT comment FROM duckdb_tables() WHERE schema_name = 'staging' AND table_name = ?",
        [table],
    ).fetchone()
    return (row[0] if row else None) or ""


def _table_section(
    con: duckdb.DuckDBPyConnection, table: str, description: str, rows: int
) -> list[str]:
    lines = [
        f"## {table}",
        "",
        description,
        "",
        "| Column | Type | Filled | Min | Max |",
        "|---|---|---|---|---|",
    ]
    columns = con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'staging' AND table_name = ? ORDER BY ordinal_position",
        [table],
    ).fetchall()
    for name, data_type in columns:
        numeric = data_type.upper().startswith(NUMERIC_TYPES) or data_type.upper().startswith(
            "DECIMAL"
        )
        if numeric:
            filled, low, high = con.execute(
                f'SELECT count("{name}"), min("{name}"), max("{name}") FROM staging.{table}'
            ).fetchone()  # type: ignore[misc]
        else:
            filled = con.execute(f'SELECT count("{name}") FROM staging.{table}').fetchone()[0]  # type: ignore[index]
            low = high = None
        share = f"{filled / rows:.0%}" if rows else "0%"
        lines.append(f"| `{name}` | {data_type} | {share} | {_fmt(low)} | {_fmt(high)} |")
    lines.append("")
    return lines

"""Read every metric of the methodology from the warehouse, one value per team and season."""

from __future__ import annotations

import duckdb
import pandas as pd

from nba_identity_lab.ingestion.catalog import CATALOG_BY_NAME
from nba_identity_lab.methodology import Methodology, Metric

VALUE_COLUMNS = ["season", "team_id", "metric", "value"]


def _columns(con: duckdb.DuckDBPyConnection, table: str) -> set[str]:
    rows = con.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'staging' AND table_name = ?",
        [table],
    ).fetchall()
    return {row[0] for row in rows}


def metric_sql(con: duckdb.DuckDBPyConnection, name: str, metric: Metric) -> tuple[str, list[str]]:
    """The SQL reading one metric, and its parameters.

    ``per: 100_possessions`` divides by the team's possessions prorated to the games the source
    table covers (its ``gp``), or to its minutes when it has no ``gp`` (hustle).
    """
    src = metric.source
    params: list[str] = []
    value = f't."{src.column}"'
    joins = ""
    if src.per == "100_possessions":
        cols = _columns(con, src.table)
        coverage = "t.gp / a.gp" if "gp" in cols else "t.min / a.min"
        value = f"100.0 * {value} / (a.poss * {coverage})"
        joins = "JOIN staging.team_advanced a USING (season, team_id)"
    filters = []
    for column, expected in src.where.items():
        filters.append(f't."{column}" = ?')
        params.append(expected)
    spec = CATALOG_BY_NAME.get(src.table)
    if spec and spec.first_reliable_season:
        filters.append("t.season >= ?")
        params.append(spec.first_reliable_season)
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    sql = (
        f"SELECT t.season, t.team_id, '{name}' AS metric, CAST({value} AS DOUBLE) AS value "
        f"FROM staging.{src.table} t {joins} {where}"
    )
    return sql, params


def extract_metrics(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    """Long table: season, team_id, metric, value.

    Unreliable seasons are left out; metrics whose source table is absent have no rows (their
    scores are then left empty, decision #21).
    """
    tables = {
        row[0]
        for row in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'staging'"
        ).fetchall()
    }
    frames = []
    for name, metric in methodology.metrics.items():
        if metric.source.table not in tables:
            continue  # e.g. no play types in historical "as of N games" snapshots
        sql, params = metric_sql(con, name, metric)
        frames.append(con.execute(sql, params).fetchdf())
    values = pd.concat(frames, ignore_index=True)[VALUE_COLUMNS]
    duplicated = values.duplicated(["season", "team_id", "metric"])
    if duplicated.any():
        example = values[duplicated].iloc[0].to_dict()
        raise ValueError(f"A metric has several values for one team-season: {example}")
    return values

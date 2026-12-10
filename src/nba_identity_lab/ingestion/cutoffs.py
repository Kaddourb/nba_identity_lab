"""Historical profiles "as of" a number of games, to measure how reliable an early profile is.

For each completed season, NBA.com is asked for the stats up to the date on which the median team
had played N games. The snapshots are stored apart from the main data, in
``data/cutoffs/g<N>/raw``, and turned into small warehouses ``data/cutoffs/g<N>.duckdb``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb

from nba_identity_lab.ingestion.catalog import CATALOG_BY_NAME, DatasetSpec
from nba_identity_lab.methodology import Methodology
from nba_identity_lab.warehouse.derived import REQUIRED_TABLES

CUTOFF_GAMES = (10, 20, 30, 41)
FIRST_SEASON = "2016-17"  # first season with every source the scores use (hustle)

# Synergy play types accept no date filter: their reliability is computed analytically.
NO_DATE_FILTER = frozenset({"play_types"})


def cutoff_dates(con: duckdb.DuckDBPyConnection, games: int) -> dict[str, date]:
    """Per completed season, the date on which the median team played its ``games``-th game."""
    rows = con.execute(
        """
        WITH g AS (
            SELECT season, team_id, game_date,
                   row_number() OVER (PARTITION BY season, team_id ORDER BY game_date) AS n
            FROM staging.team_game_log
        )
        SELECT season, quantile_disc(game_date, 0.5) FILTER (WHERE n = ?) AS cutoff
        FROM g
        WHERE season >= ?
        GROUP BY season
        HAVING count(DISTINCT team_id) FILTER (WHERE n >= 82 * 0.75) > 0
        ORDER BY season
        """,
        [games, FIRST_SEASON],
    ).fetchall()
    return {season: cutoff for season, cutoff in rows if cutoff is not None}


def datasets_for_cutoffs(methodology: Methodology) -> list[DatasetSpec]:
    """The datasets the methodology needs, except those without a date filter."""
    tables = {metric.source.table for metric in methodology.metrics.values()}
    tables |= set(REQUIRED_TABLES) | {"player_team_base"}
    tables -= NO_DATE_FILTER
    return [CATALOG_BY_NAME[t] for t in sorted(tables) if t in CATALOG_BY_NAME]


def cutoff_dir(data_dir: Path, games: int) -> Path:
    return data_dir / "cutoffs" / f"g{games}"


def date_param(day: date) -> dict[str, str]:
    return {"date_to_nullable": day.strftime("%m/%d/%Y")}

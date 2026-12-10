"""Data-quality checks on the staging tables.

Statuses:

* ``fail``: the data is inconsistent and must not be used until fixed (pipeline bug or bad data).
* ``warn``: a known or plausible limitation of the source, to be reviewed and documented.
* ``ok``: the check passed.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

import duckdb

from nba_identity_lab.ingestion.catalog import CATALOG

Status = Literal["ok", "warn", "fail"]
TEAMS_PER_SEASON = 30

# Columns named *_pct are shares in [0, 1], except these (allowed range, reason):
PCT_EXCEPTIONS: dict[str, tuple[float, float, str]] = {
    "tm_tov_pct": (0, 100, "reported on a 0-100 scale in some tables"),
    "e_tov_pct": (0, 100, "reported on a 0-100 scale"),
    "tov_pct": (0, 100, "reported on a 0-100 scale in some tables"),
    "opp_tov_pct": (0, 100, "reported on a 0-100 scale in some tables"),
    "efg_pct": (0, 1.5, "a made three counts 1.5: tiny samples exceed 1"),
    "ts_pct": (0, 1.5, "free throws and threes: tiny samples exceed 1"),
    "paint_touch_pts_pct": (0, 3, "points per paint touch, not a share"),
    "post_touch_pts_pct": (0, 3, "points per post touch, not a share"),
}

# Player tracking (cameras) misses a few games per season for some teams: a known
# limitation of the source, not a pipeline error, up to this many games.
TRACKING_MISSING_GAMES_TOLERANCE = 5

# Per-team player minutes should equal five players x team minutes (rounding aside).
PLAYER_MINUTES_RATIO_RANGE = (0.98, 1.02)

# Offensive play-type frequencies should cover (almost) all possessions of a team.
PLAY_TYPE_SHARE_RANGE = (0.95, 1.05)


@dataclass(frozen=True)
class CheckResult:
    check: str
    table: str
    status: Status
    detail: str


def _tables(con: duckdb.DuckDBPyConnection) -> set[str]:
    rows = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'staging'"
    ).fetchall()
    return {row[0] for row in rows}


def _columns(con: duckdb.DuckDBPyConnection, table: str) -> list[str]:
    rows = con.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'staging' AND table_name = ? ORDER BY ordinal_position",
        [table],
    ).fetchall()
    return [row[0] for row in rows]


def check_coverage(con: duckdb.DuckDBPyConnection, seasons: Iterable[str]) -> list[CheckResult]:
    """Every team-level table has exactly 30 teams per season."""
    results = []
    tables = _tables(con)
    for spec in CATALOG:
        if spec.grain not in ("team", "team_play_type", "player_team"):
            continue
        if spec.name not in tables:
            results.append(CheckResult("coverage", spec.name, "fail", "table missing"))
            continue
        counts = dict(
            con.execute(
                f"SELECT season, count(DISTINCT team_id) FROM staging.{spec.name} GROUP BY season"
            ).fetchall()
        )
        for season in seasons:
            teams = counts.get(season, 0)
            if teams == TEAMS_PER_SEASON:
                continue
            status: Status = "warn"
            detail = f"{season}: {teams} teams" + (" (not available)" if teams == 0 else "")
            results.append(CheckResult("coverage", spec.name, status, detail))
        if all(counts.get(season, 0) == TEAMS_PER_SEASON for season in seasons):
            results.append(CheckResult("coverage", spec.name, "ok", "30 teams every season"))
    return results


def check_unique_keys(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    results = []
    tables = _tables(con)
    for spec in CATALOG:
        if spec.name not in tables:
            continue
        keys = ", ".join(spec.keys)
        duplicates = con.execute(
            f"SELECT count(*) FROM (SELECT {keys} FROM staging.{spec.name} "
            f"GROUP BY {keys} HAVING count(*) > 1)"
        ).fetchone()[0]  # type: ignore[index]
        status: Status = "ok" if duplicates == 0 else "fail"
        results.append(
            CheckResult("unique_keys", spec.name, status, f"{duplicates} duplicated ({keys})")
        )
    return results


def check_games_played(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """Games played agree between team_base and every other team table that reports them."""
    results = []
    tables = _tables(con)
    if "team_base" not in tables:
        return results
    for spec in CATALOG:
        if spec.grain != "team" or spec.name == "team_base" or spec.name not in tables:
            continue
        if "gp" not in _columns(con, spec.name):
            continue
        mismatches = con.execute(
            f"""
            SELECT t.season, b.team_id, b.gp, t.gp
            FROM staging.{spec.name} t
            JOIN staging.team_base b USING (season, team_id)
            WHERE t.gp <> b.gp
            ORDER BY abs(b.gp - t.gp) DESC
            """
        ).fetchall()
        worst = max((abs(base - other) for _, _, base, other in mismatches), default=0)
        status: Status = "ok"
        if mismatches:
            tolerated = (
                spec.name.startswith("tracking_") and worst <= TRACKING_MISSING_GAMES_TOLERANCE
            )
            status = "warn" if tolerated else "fail"
        detail = f"{len(mismatches)} team-seasons differ from team_base"
        if mismatches:
            detail += f" (up to {worst} games), e.g. {mismatches[0]}"
        results.append(CheckResult("games_played", spec.name, status, detail))
    return results


def check_game_log_totals(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """The game log adds up to the season totals (games and points)."""
    tables = _tables(con)
    if not {"team_game_log", "team_base"} <= tables:
        return []
    mismatches = con.execute(
        """
        SELECT b.season, b.team_id, b.gp, g.games, b.pts, g.pts
        FROM staging.team_base b
        JOIN (
            SELECT season, team_id, count(*) AS games, sum(pts) AS pts
            FROM staging.team_game_log GROUP BY season, team_id
        ) g USING (season, team_id)
        WHERE b.gp <> g.games OR b.pts <> g.pts
        """
    ).fetchall()
    status: Status = "ok" if not mismatches else "fail"
    detail = f"{len(mismatches)} team-seasons where games/points differ"
    if mismatches:
        detail += f", e.g. {mismatches[0]}"
    return [CheckResult("game_log_totals", "team_game_log", status, detail)]


def check_percent_ranges(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """Columns named ``*_pct`` hold shares between 0 and 1 (see ``PCT_EXCEPTIONS``)."""
    results = []
    for table in sorted(_tables(con)):
        bad = []
        for column in _columns(con, table):
            if not column.endswith("_pct"):
                continue
            low, high, _reason = PCT_EXCEPTIONS.get(column, (0, 1, ""))
            outside = con.execute(
                f'SELECT count(*) FROM staging.{table} WHERE "{column}" < ? OR "{column}" > ?',
                [low, high],
            ).fetchone()[0]  # type: ignore[index]
            if outside:
                bad.append(f"{column} ({outside} rows outside [{low}, {high}])")
        status: Status = "ok" if not bad else "fail"
        detail = "all *_pct within their range" if not bad else ", ".join(bad)
        results.append(CheckResult("percent_range", table, status, detail))
    return results


def check_play_type_shares(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """Offensive play-type frequencies of a team sum to about 100% of its possessions."""
    if "play_types" not in _tables(con):
        return []
    low, high = PLAY_TYPE_SHARE_RANGE
    rows = con.execute(
        f"""
        SELECT season, count(*) AS teams,
               count(*) FILTER (WHERE share NOT BETWEEN {low} AND {high}) AS off_range,
               min(share), max(share)
        FROM (
            SELECT season, team_id, sum(poss_pct) AS share
            FROM staging.play_types WHERE type_grouping = 'offensive'
            GROUP BY season, team_id
        ) GROUP BY season ORDER BY season
        """
    ).fetchall()
    results = []
    for season, _teams, off_range, lowest, highest in rows:
        status: Status = "ok" if off_range == 0 else "warn"
        results.append(
            CheckResult(
                "play_type_shares",
                "play_types",
                status,
                f"{season}: offensive shares sum to {lowest:.3f}-{highest:.3f}",
            )
        )
    return results


def check_player_team_minutes(con: duckdb.DuckDBPyConnection) -> list[CheckResult]:
    """Per-team player minutes add up to five players on the floor for every team minute."""
    if not {"player_team_base", "team_base"} <= _tables(con):
        return []
    low, high = PLAYER_MINUTES_RATIO_RANGE
    row = con.execute(
        f"""
        SELECT count(*) FILTER (WHERE ratio NOT BETWEEN {low} AND {high}), min(ratio), max(ratio)
        FROM (
            SELECT p.season, p.team_id, sum(p.min) / (5 * any_value(b.min)) AS ratio
            FROM staging.player_team_base p
            JOIN staging.team_base b USING (season, team_id)
            GROUP BY p.season, p.team_id
        )
        """
    ).fetchone()
    off_range, lowest, highest = row  # type: ignore[misc]
    status: Status = "ok" if off_range == 0 else "fail"
    detail = f"player minutes / (5 x team minutes) from {lowest:.3f} to {highest:.3f}"
    return [CheckResult("player_minutes", "player_team_base", status, detail)]


def run_checks(con: duckdb.DuckDBPyConnection, seasons: Iterable[str]) -> list[CheckResult]:
    seasons = list(seasons)
    return [
        *check_coverage(con, seasons),
        *check_unique_keys(con),
        *check_games_played(con),
        *check_game_log_totals(con),
        *check_percent_ranges(con),
        *check_play_type_shares(con),
        *check_player_team_minutes(con),
    ]

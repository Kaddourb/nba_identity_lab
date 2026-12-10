"""Derived team metrics that combine several staging tables.

``config/methodology.yaml`` reads one column per metric. When a metric needs several tables
(a ratio across tables, or a subtraction), its formula is written here once, in SQL, and stored in
``staging.team_derived`` so that the methodology can reference it like any other column.
"""

from __future__ import annotations

import duckdb

DERIVED_TABLE = "team_derived"
DERIVED_DESCRIPTION = (
    "Team metrics computed from several tables (formulas in warehouse/derived.py)."
)

REQUIRED_TABLES = frozenset(
    {
        "team_advanced",
        "team_base",
        "team_shot_zones",
        "tracking_pull_up",
        "play_types",
        "team_opponent",
        "team_shot_zones_opponent",
    }
)

DERIVED_SQL = """
CREATE TABLE staging.team_derived AS
SELECT
    a.season,
    a.season_type,
    a.snapshot_date,
    a.team_id,
    -- Shot profile: share of field-goal attempts by zone.
    1.0 * b.fg3a / b.fga AS three_point_rate,
    1.0 * z.restricted_area_fga / b.fga AS rim_rate,
    1.0 * z.mid_range_fga / b.fga AS midrange_rate,
    -- Shot creation: pull-up attempts over the attempts of the games tracking covered.
    1.0 * pu.pull_up_fga / (b.fga * pu.gp / b.gp) AS pull_up_share,
    -- Half-court efficiency: points per 100 possessions outside transition (Synergy), so that
    -- transition is not counted again after Pace & Transition.
    100.0 * (b.pts - tr.pts) / (a.poss - tr.poss) AS halfcourt_efficiency,
    -- Shot profile allowed: share of opponents' field-goal attempts by zone.
    1.0 * o.opp_fg3a / o.opp_fga AS opp_three_point_rate,
    1.0 * oz.restricted_area_opp_fga / o.opp_fga AS opp_rim_rate,
    1.0 * oz.mid_range_opp_fga / o.opp_fga AS opp_midrange_rate,
    -- Half-court defense: points allowed per 100 possessions outside opponents' transition.
    100.0 * (o.opp_pts - td.pts) / (a.poss - td.poss) AS halfcourt_defensive_rating
FROM staging.team_advanced a
JOIN staging.team_base b USING (season, team_id)
JOIN staging.team_shot_zones z USING (season, team_id)
JOIN staging.tracking_pull_up pu USING (season, team_id)
JOIN staging.team_opponent o USING (season, team_id)
JOIN staging.team_shot_zones_opponent oz USING (season, team_id)
JOIN staging.play_types tr
  ON tr.season = a.season AND tr.team_id = a.team_id
 AND tr.play_type = 'transition' AND tr.type_grouping = 'offensive'
JOIN staging.play_types td
  ON td.season = a.season AND td.team_id = a.team_id
 AND td.play_type = 'transition' AND td.type_grouping = 'defensive'
ORDER BY a.season, a.team_id
"""


STRUCTURE_TABLE = "team_structure"
STRUCTURE_DESCRIPTION = (
    "Roster structure per team and season, from per-team player stats (formulas in "
    "warehouse/derived.py). Context, not playing style (decision #19)."
)

# Built from player_team_base: a traded player counts only for the games he played for each team.
# "Plays" approximate the possessions a player uses: FGA + 0.44 x FTA + TOV.
STRUCTURE_SQL = """
CREATE TABLE staging.team_structure AS
WITH players AS (
    SELECT season, season_type, snapshot_date, team_id, player_id, age, min,
           fga, fga + 0.44 * fta + tov AS plays
    FROM staging.player_team_base
    WHERE min > 0
), shares AS (
    SELECT *,
        plays / nullif(sum(plays) OVER team, 0) AS play_share,
        fga / nullif(sum(fga) OVER team, 0) AS fga_share,
        min / sum(min) OVER team AS min_share,
        row_number() OVER (PARTITION BY season, team_id ORDER BY fga DESC, player_id) AS fga_rank,
        row_number() OVER (PARTITION BY season, team_id ORDER BY min DESC, player_id) AS min_rank
    FROM players
    WINDOW team AS (PARTITION BY season, team_id)
), previous AS (
    -- The same player on the same team, one season earlier.
    SELECT DISTINCT team_id, player_id,
           (CAST(substr(season, 1, 4) AS INTEGER) + 1) AS next_start_year
    FROM staging.player_team_base
    WHERE min > 0
)
SELECT
    s.season,
    any_value(s.season_type) AS season_type,
    any_value(s.snapshot_date) AS snapshot_date,
    s.team_id,
    -- Concentration: Herfindahl index of plays (1/n if shared equally, 1 if one player).
    sum(s.play_share * s.play_share) AS usage_concentration,
    sum(s.fga_share) FILTER (WHERE s.fga_rank <= 2) AS top2_shot_share,
    max(s.play_share) AS top_player_play_share,
    -- Depth: effective number of players by minutes, and minutes outside the top five.
    1.0 / sum(s.min_share * s.min_share) AS rotation_depth,
    coalesce(sum(s.min_share) FILTER (WHERE s.min_rank > 5), 0) AS bench_minutes_share,
    -- Experience: average age weighted by minutes.
    sum(s.min_share * s.age) AS minutes_weighted_age,
    -- Continuity: share of minutes played by players who played for the team the season before.
    -- Unknown (NULL) when the previous season was not ingested (the first season).
    CASE WHEN CAST(substr(s.season, 1, 4) AS INTEGER) IN (SELECT next_start_year FROM previous)
         THEN coalesce(sum(s.min_share) FILTER (WHERE p.player_id IS NOT NULL), 0)
    END AS continuity
FROM shares s
LEFT JOIN previous p
  ON p.team_id = s.team_id AND p.player_id = s.player_id
 AND p.next_start_year = CAST(substr(s.season, 1, 4) AS INTEGER)
GROUP BY s.season, s.team_id
ORDER BY s.season, s.team_id
"""


def _create(con: duckdb.DuckDBPyConnection, sql: str, table: str, description: str) -> int:
    con.execute(sql)
    con.execute(f"COMMENT ON TABLE staging.{table} IS '{description}'")
    count: int = con.execute(f"SELECT count(*) FROM staging.{table}").fetchone()[0]  # type: ignore[index]
    return count


def build_derived(con: duckdb.DuckDBPyConnection, available: set[str]) -> int | None:
    """Create ``staging.team_derived``; return its row count, or None if inputs are missing."""
    if not REQUIRED_TABLES <= available:
        return None
    return _create(con, DERIVED_SQL, DERIVED_TABLE, DERIVED_DESCRIPTION)


def build_structure(con: duckdb.DuckDBPyConnection, available: set[str]) -> int | None:
    """Create ``staging.team_structure``; return its row count, or None if inputs are missing."""
    if "player_team_base" not in available:
        return None
    return _create(con, STRUCTURE_SQL, STRUCTURE_TABLE, STRUCTURE_DESCRIPTION)

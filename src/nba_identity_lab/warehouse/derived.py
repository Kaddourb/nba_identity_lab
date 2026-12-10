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
    {"team_advanced", "team_base", "team_shot_zones", "tracking_pull_up", "play_types"}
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
    100.0 * (b.pts - tr.pts) / (a.poss - tr.poss) AS halfcourt_efficiency
FROM staging.team_advanced a
JOIN staging.team_base b USING (season, team_id)
JOIN staging.team_shot_zones z USING (season, team_id)
JOIN staging.tracking_pull_up pu USING (season, team_id)
JOIN staging.play_types tr
  ON tr.season = a.season AND tr.team_id = a.team_id
 AND tr.play_type = 'transition' AND tr.type_grouping = 'offensive'
ORDER BY a.season, a.team_id
"""


def build_derived(con: duckdb.DuckDBPyConnection, available: set[str]) -> int | None:
    """Create ``staging.team_derived``; return its row count, or None if inputs are missing."""
    if not REQUIRED_TABLES <= available:
        return None
    con.execute(DERIVED_SQL)
    con.execute(f"COMMENT ON TABLE staging.{DERIVED_TABLE} IS '{DERIVED_DESCRIPTION}'")
    count: int = con.execute(f"SELECT count(*) FROM staging.{DERIVED_TABLE}").fetchone()[0]  # type: ignore[index]
    return count

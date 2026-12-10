import duckdb
import pytest

from nba_identity_lab.warehouse.derived import build_derived


@pytest.fixture
def con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("CREATE SCHEMA staging")
    key = "'2025-26' AS season, 'Regular Season' AS season_type, DATE '2026-12-10' AS snapshot_date"
    con.execute(f"CREATE TABLE staging.team_advanced AS SELECT {key}, 1 AS team_id, 8000 AS poss")
    con.execute(
        f"CREATE TABLE staging.team_base AS SELECT {key}, 1 AS team_id, 80 AS gp, "
        "8000 AS fga, 3200 AS fg3a, 9000 AS pts"
    )
    con.execute(
        f"CREATE TABLE staging.team_shot_zones AS SELECT {key}, 1 AS team_id, "
        "2400 AS restricted_area_fga, 800 AS mid_range_fga"
    )
    # Tracking covered 78 of the 80 games.
    con.execute(
        f"CREATE TABLE staging.tracking_pull_up AS SELECT {key}, 1 AS team_id, 78 AS gp, "
        "1950 AS pull_up_fga"
    )
    con.execute(
        f"CREATE TABLE staging.play_types AS SELECT {key}, 1 AS team_id, "
        "'transition' AS play_type, 'offensive' AS type_grouping, 1500 AS poss, 1800 AS pts"
    )
    return con


def test_derived_formulas(con) -> None:
    tables = {"team_advanced", "team_base", "team_shot_zones", "tracking_pull_up", "play_types"}
    assert build_derived(con, tables) == 1
    row = con.execute(
        "SELECT three_point_rate, rim_rate, midrange_rate, pull_up_share, halfcourt_efficiency "
        "FROM staging.team_derived"
    ).fetchone()
    assert row == pytest.approx(
        (
            0.40,  # 3200 / 8000
            0.30,  # 2400 / 8000
            0.10,  # 800 / 8000
            1950 / (8000 * 78 / 80),  # = 0.25: attempts prorated to the tracked games
            100 * (9000 - 1800) / (8000 - 1500),  # points per 100 outside transition
        )
    )


def test_skipped_when_inputs_are_missing(con) -> None:
    assert build_derived(con, {"team_base"}) is None

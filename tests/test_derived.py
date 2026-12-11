import duckdb
import pytest

from nba_identity_lab.warehouse.derived import REQUIRED_TABLES, build_derived


@pytest.fixture
def con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("CREATE SCHEMA staging")
    key = "'2025-26' AS season, 'Regular Season' AS season_type, DATE '2026-12-10' AS snapshot_date"
    con.execute(f"CREATE TABLE staging.team_advanced AS SELECT {key}, 1 AS team_id, 8000 AS poss")
    con.execute(
        f"CREATE TABLE staging.team_base AS SELECT {key}, 1 AS team_id, 80 AS gp, "
        "8000 AS fga, 3200 AS fg3a, 9000 AS pts, 3600 AS fgm, 1200 AS fg3m, 1600 AS ftm"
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
        f"CREATE TABLE staging.team_opponent AS SELECT {key}, 1 AS team_id, "
        "7500 AS opp_fga, 3000 AS opp_fg3a, 8800 AS opp_pts, "
        "3300 AS opp_fgm, 1050 AS opp_fg3m, 1500 AS opp_ftm"
    )
    con.execute(
        f"CREATE TABLE staging.team_shot_zones_opponent AS SELECT {key}, 1 AS team_id, "
        "1875 AS restricted_area_opp_fga, 750 AS mid_range_opp_fga"
    )
    con.execute(
        f"CREATE TABLE staging.play_types AS "
        f"SELECT {key}, 1 AS team_id, 'transition' AS play_type, 'offensive' AS type_grouping, "
        "1500 AS poss, 1800 AS pts "
        f"UNION ALL SELECT {key}, 1, 'transition', 'defensive', 1200, 1320"
    )
    return con


def test_derived_formulas(con) -> None:
    assert build_derived(con, set(REQUIRED_TABLES) | {"play_types"}) == 1
    row = con.execute(
        "SELECT three_point_rate, rim_rate, midrange_rate, pull_up_share, halfcourt_efficiency, "
        "opp_three_point_rate, opp_rim_rate, opp_midrange_rate, halfcourt_defensive_rating "
        "FROM staging.team_derived"
    ).fetchone()
    assert row == pytest.approx(
        (
            0.40,  # 3200 / 8000
            0.30,  # 2400 / 8000
            0.10,  # 800 / 8000
            1950 / (8000 * 78 / 80),  # = 0.25: attempts prorated to the tracked games
            100 * (9000 - 1800) / (8000 - 1500),  # points per 100 outside transition
            0.40,  # 3000 / 7500
            0.25,  # 1875 / 7500
            0.10,  # 750 / 7500
            100 * (8800 - 1320) / (8000 - 1200),  # allowed per 100 outside opp. transition
        )
    )


def test_skipped_when_inputs_are_missing(con) -> None:
    assert build_derived(con, {"team_base"}) is None


def test_without_play_types_halfcourt_metrics_are_empty(con) -> None:
    """Historical "as of N games" snapshots have no Synergy data."""
    assert build_derived(con, set(REQUIRED_TABLES)) == 1
    row = con.execute(
        "SELECT three_point_rate, halfcourt_efficiency, halfcourt_defensive_rating "
        "FROM staging.team_derived"
    ).fetchone()
    assert row[0] == pytest.approx(0.40)
    assert row[1:] == (None, None)


def test_shooting_splits_for_cards(con) -> None:
    build_derived(con, set(REQUIRED_TABLES))
    row = con.execute(
        "SELECT two_point_pct, free_throw_points_per_fga, opp_two_point_pct, "
        "opp_free_throw_points_per_fga FROM staging.team_derived"
    ).fetchone()
    assert row == pytest.approx((2400 / 4800, 1600 / 8000, 2250 / 4500, 1500 / 7500))

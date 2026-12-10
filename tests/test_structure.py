from datetime import date

import duckdb
import pytest

from nba_identity_lab.ingestion.raw_store import RawStore
from nba_identity_lab.warehouse.build import build_warehouse
from nba_identity_lab.warehouse.derived import build_structure
from tests.helpers import make_response


@pytest.fixture
def con() -> duckdb.DuckDBPyConnection:
    """Team 1 in 2025-26: A and B were already there in 2024-25; C was traded in, D was not."""
    con = duckdb.connect()
    con.execute("CREATE SCHEMA staging")
    rows = [
        # season, team, player, age, min, fga, fta, tov
        ("2024-25", 1, "A", 27, 2000, 1200, 0, 0),
        ("2024-25", 1, "B", 30, 2000, 800, 0, 0),
        ("2024-25", 2, "C", 25, 2000, 500, 0, 0),
        ("2025-26", 1, "A", 28, 1000, 600, 0, 0),
        ("2025-26", 1, "B", 31, 1000, 200, 0, 0),
        ("2025-26", 1, "C", 26, 1000, 100, 0, 0),
        ("2025-26", 1, "D", 21, 1000, 100, 0, 0),
    ]
    con.execute(
        "CREATE TABLE staging.player_team_base (season VARCHAR, team_id INTEGER, "
        "player_id VARCHAR, age DOUBLE, min DOUBLE, fga DOUBLE, fta DOUBLE, tov DOUBLE, "
        "season_type VARCHAR DEFAULT 'Regular Season', "
        "snapshot_date DATE DEFAULT DATE '2026-12-10')"
    )
    con.executemany(
        "INSERT INTO staging.player_team_base "
        "(season, team_id, player_id, age, min, fga, fta, tov) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    return con


def test_structure_formulas(con) -> None:
    assert build_structure(con, {"player_team_base"}) == 3
    row = con.execute(
        "SELECT usage_concentration, top2_shot_share, top_player_play_share, rotation_depth, "
        "bench_minutes_share, minutes_weighted_age, continuity "
        "FROM staging.team_structure WHERE season = '2025-26' AND team_id = 1"
    ).fetchone()
    assert row == pytest.approx(
        (
            0.6**2 + 0.2**2 + 0.1**2 + 0.1**2,  # plays shares 600/1000, 200, 100, 100
            0.8,  # A + B take 800 of 1000 attempts
            0.6,
            4.0,  # four players with equal minutes
            0.0,  # nobody outside the top five
            (28 + 31 + 26 + 21) / 4,
            0.5,  # A and B played for team 1 in 2024-25; C (other team) and D did not
        )
    )
    first_season = con.execute(
        "SELECT continuity FROM staging.team_structure WHERE season = '2024-25'"
    ).fetchall()
    assert first_season == [(None,), (None,)]  # no 2023-24 data: continuity is unknown


def test_rows_belong_to_the_requested_team(tmp_path) -> None:
    """NBA.com reports the player's current team in TEAM_ID: the build uses the requested one."""
    store = RawStore(tmp_path / "raw", "Regular Season")
    response = make_response(
        ["PLAYER_ID", "TEAM_ID", "TEAM_ABBREVIATION", "AGE", "MIN", "FGA", "FTA", "TOV"],
        [[7, 1610612740, "NOP", 24.0, 500.0, 200, 40, 20]],
    )
    meta = {"params": {"team_id_nullable": "1610612738"}}
    store.save("2025-26", "player_team_base", "1610612738", date(2026, 12, 10), response, meta)
    db = tmp_path / "w.duckdb"
    build_warehouse(store, db)
    with duckdb.connect(str(db), read_only=True) as built:
        assert built.execute(
            "SELECT team_id, player_current_team_id, player_current_team_abbreviation "
            "FROM staging.player_team_base"
        ).fetchone() == (1610612738, 1610612740, "NOP")

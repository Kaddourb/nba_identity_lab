from datetime import date

import duckdb
import pytest

from nba_identity_lab.ingestion.catalog import PLAY_TYPES
from nba_identity_lab.ingestion.raw_store import RawStore
from nba_identity_lab.warehouse.build import build_warehouse, staging_select
from nba_identity_lab.warehouse.checks import run_checks
from nba_identity_lab.warehouse.dictionary import generate_dictionary
from tests.helpers import (
    game_log_response,
    play_types_response,
    team_advanced_response,
    team_base_response,
)

SEASON = "2025-26"


def save(store, dataset, response, variant="all", day=date(2026, 12, 10)):
    store.save(SEASON, dataset, variant, day, response, meta={})


@pytest.fixture
def store(tmp_path) -> RawStore:
    store = RawStore(tmp_path / "raw", "Regular Season")
    save(store, "team_base", team_base_response(gp=81), day=date(2026, 12, 9))
    save(store, "team_base", team_base_response(gp=82))  # latest snapshot wins
    save(store, "team_advanced", team_advanced_response())
    save(store, "team_game_log", game_log_response())
    share = 1 / len(PLAY_TYPES)
    for play_type in PLAY_TYPES:
        response = play_types_response(play_type, "Offensive", share)
        save(store, "play_types", response, variant=f"{play_type.lower()}__offensive")
    return store


def build(store, tmp_path) -> duckdb.DuckDBPyConnection:
    db = tmp_path / "warehouse.duckdb"
    build_warehouse(store, db)
    return duckdb.connect(str(db), read_only=True)


def test_staging_uses_latest_snapshot_and_snake_case(store, tmp_path) -> None:
    con = build(store, tmp_path)
    columns = [c[0] for c in con.execute("DESCRIBE staging.team_base").fetchall()]
    assert columns == [
        "season",
        "season_type",
        "snapshot_date",
        "team_id",
        "team_name",
        "gp",
        "pts",
        "fg_pct",
    ]
    assert "PTS_RANK" in [c[0] for c in con.execute("DESCRIBE raw.team_base").fetchall()]
    assert con.execute("SELECT DISTINCT gp FROM staging.team_base").fetchall() == [(82,)]


def test_dim_team_and_typed_columns(store, tmp_path) -> None:
    con = build(store, tmp_path)
    assert con.execute("SELECT count(*) FROM staging.dim_team").fetchone() == (30,)
    game_date_type = con.execute(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name = 'team_game_log' AND column_name = 'game_date'"
    ).fetchone()
    assert game_date_type == ("DATE",)
    assert con.execute("SELECT DISTINCT type_grouping FROM staging.play_types").fetchall() == [
        ("offensive",)
    ]


def test_checks_pass_on_consistent_data(store, tmp_path) -> None:
    con = build(store, tmp_path)
    results = run_checks(con, [SEASON])
    failures = [r for r in results if r.status == "fail"]
    # Only the datasets absent from this small fixture are reported as missing.
    assert {r.check for r in failures} == {"coverage"}
    assert all(r.detail == "table missing" for r in failures)
    by_check = {(r.check, r.table): r.status for r in results}
    assert by_check[("coverage", "team_base")] == "ok"
    assert by_check[("unique_keys", "play_types")] == "ok"
    assert by_check[("games_played", "team_advanced")] == "ok"
    assert by_check[("game_log_totals", "team_game_log")] == "ok"
    assert by_check[("percent_range", "team_advanced")] == "ok"  # tm_tov_pct is on 0-100
    assert by_check[("play_type_shares", "play_types")] == "ok"


def test_checks_catch_inconsistencies(store, tmp_path) -> None:
    save(store, "team_advanced", team_advanced_response(gp=80), day=date(2026, 12, 11))
    bad_base = team_base_response()
    bad_base["resultSets"][0]["rowSet"][0][4] = 1.7  # FG_PCT above 1
    save(store, "team_base", bad_base, day=date(2026, 12, 11))
    con = build(store, tmp_path)
    by_check = {(r.check, r.table): r.status for r in run_checks(con, [SEASON])}
    assert by_check[("games_played", "team_advanced")] == "fail"
    assert by_check[("percent_range", "team_base")] == "fail"


@pytest.mark.parametrize(("tracking_gp", "expected"), [(82, "ok"), (79, "warn"), (70, "fail")])
def test_tracking_may_miss_a_few_games(store, tmp_path, tracking_gp, expected) -> None:
    save(store, "tracking_passing", team_advanced_response(gp=tracking_gp))
    con = build(store, tmp_path)
    by_check = {(r.check, r.table): r.status for r in run_checks(con, [SEASON])}
    assert by_check[("games_played", "tracking_passing")] == expected


def test_efg_pct_may_exceed_one_but_not_one_and_a_half(store, tmp_path) -> None:
    def player_response(efg: float) -> dict:
        return {
            "resultSets": [
                {
                    "name": "P",
                    "headers": ["PLAYER_ID", "TEAM_ID", "EFG_PCT"],
                    "rowSet": [[1, 1610612737, efg]],
                }
            ]
        }

    save(store, "player_advanced", player_response(1.5))
    by_check = {(r.check, r.table): r.status for r in run_checks(build(store, tmp_path), [SEASON])}
    assert by_check[("percent_range", "player_advanced")] == "ok"

    save(store, "player_advanced", player_response(1.6), day=date(2026, 12, 11))
    by_check = {(r.check, r.table): r.status for r in run_checks(build(store, tmp_path), [SEASON])}
    assert by_check[("percent_range", "player_advanced")] == "fail"


def test_staging_select_rejects_colliding_names() -> None:
    with pytest.raises(ValueError, match="two columns"):
        staging_select("x", ["TEAM_ID", "team_id"])


def test_dictionary_lists_tables_and_columns(store, tmp_path) -> None:
    con = build(store, tmp_path)
    text = generate_dictionary(con, date(2026, 12, 10))
    assert "| [`team_base`](#team_base) | season, team_id | 2025-26 → 2025-26 (1) | 30 |" in text
    assert "| `fg_pct` | DOUBLE | 100% | 0.45 | 0.45 |" in text

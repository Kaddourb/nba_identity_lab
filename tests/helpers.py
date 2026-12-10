"""Shared test helpers. Tests never call stats.nba.com: responses are small synthetic
fixtures with the same structure as the real ones (no real NBA data in the repository)."""

from __future__ import annotations

from typing import Any

TEAM_IDS = [1610612737 + i for i in range(30)]


def make_response(headers: list[Any], rows: list[list[Any]], name: str = "Set") -> dict[str, Any]:
    return {
        "resource": "test",
        "parameters": {},
        "resultSets": [{"name": name, "headers": headers, "rowSet": rows}],
    }


def team_base_response(gp: int = 82) -> dict[str, Any]:
    headers = ["TEAM_ID", "TEAM_NAME", "GP", "PTS", "FG_PCT", "PTS_RANK"]
    rows = [[tid, f"Team {i}", gp, 100 * gp + i, 0.45, i + 1] for i, tid in enumerate(TEAM_IDS)]
    return make_response(headers, rows)


def team_advanced_response(gp: int = 82) -> dict[str, Any]:
    headers = ["TEAM_ID", "TEAM_NAME", "GP", "PACE", "TM_TOV_PCT", "AST_PCT"]
    rows = [[tid, f"Team {i}", gp, 99.5, 13.2, 0.6] for i, tid in enumerate(TEAM_IDS)]
    return make_response(headers, rows)


def play_types_response(play_type: str, side: str, share: float) -> dict[str, Any]:
    headers = [
        "SEASON_ID",
        "TEAM_ID",
        "TEAM_ABBREVIATION",
        "PLAY_TYPE",
        "TYPE_GROUPING",
        "POSS_PCT",
    ]
    rows = [["22025", tid, f"T{i:02d}", play_type, side, share] for i, tid in enumerate(TEAM_IDS)]
    return make_response(headers, rows)


def game_log_response(games: int = 82) -> dict[str, Any]:
    headers = [
        "SEASON_ID",
        "TEAM_ID",
        "TEAM_ABBREVIATION",
        "TEAM_NAME",
        "GAME_ID",
        "GAME_DATE",
        "PTS",
    ]
    rows = []
    for i, tid in enumerate(TEAM_IDS):
        for g in range(games):
            # points chosen so that the season total equals team_base: 100 * gp + i
            pts = 100 + (i if g == 0 else 0)
            rows.append(
                ["22025", tid, f"T{i:02d}", f"Team {i}", f"g{g:03d}{i:02d}", "2025-10-21", pts]
            )
    return make_response(headers, rows)

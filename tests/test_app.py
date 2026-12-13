import os
from pathlib import Path

import pandas as pd

from nba_identity_lab.app.data import (
    LOGO_FILES,
    TEAM_COLORS,
    league_page,
    logo,
    matchup_edges,
    methodology_page,
    team_page,
)
from nba_identity_lab.export import badge_description, format_value
from nba_identity_lab.methodology import load_methodology

METHODOLOGY = load_methodology(Path(__file__).parents[1] / "config" / "methodology.yaml")
KEY = {"season": "2026-27", "team_id": 1}


def test_values_are_formatted_by_unit() -> None:
    assert format_value("three_point_pct", 0.3567) == "35.7%"
    assert format_value("transition_ppp", 1.137) == "1.14"
    assert format_value("free_throw_points_per_fga", 0.2) == "0.20"
    assert format_value("offensive_rating", 118.43) == "118.4"
    assert format_value("pace", None) == "-"


def test_badge_description_names_the_score_and_the_threshold() -> None:
    assert badge_description(METHODOLOGY, "pace_transition.style", "high", 85) == (
        "Pace & Transition style (pace, transition frequency) in the top 15% of the league."
    )
    assert badge_description(METHODOLOGY, "team_structure.continuity", "low", 15) == (
        "Continuity in the bottom 15% of the league."
    )


def tables() -> dict[str, pd.DataFrame]:
    """One synthetic team-season with one card, two badges and both verdict sides."""
    return {
        "teams": pd.DataFrame(
            [
                {
                    **KEY,
                    "abbreviation": "SAS",
                    "name": "San Antonio",
                    "gp": 25,
                    "w": 20,
                    "l": 5,
                    "net_rating": 10.94,
                    "snapshot_date": pd.Timestamp("2026-12-10"),
                    "offensive_archetype": "Motion Offense",
                    "defensive_archetype": None,
                    "offensive_match": 84.2,
                    "offensive_runner_up": "Five-Out Motion",
                    "offensive_description": "Plays fast.",
                    "overall": 79,
                    "overall_rank": 1,
                }
            ]
        ),
        "cards": pd.DataFrame(
            [
                {
                    **KEY,
                    "card": "offense",
                    "label": "Offense",
                    "rated": True,
                    "rating": 73,
                    "tier": "silver",
                    "rank": 4,
                    "target": "Offensive rating",
                    "position": 3,
                }
            ]
        ),
        "card_stats": pd.DataFrame(
            [
                {
                    **KEY,
                    "card": "offense",
                    "position": 1,
                    "code": "ORB",
                    "display": 60.0,
                    "label": "Offensive rebounding",
                    "value_text": "31.8%",
                    "weight": 0.21,
                    "confidence": "low",
                },
                {
                    **KEY,
                    "card": "offense",
                    "position": 0,
                    "code": "2PT",
                    "display": 71.0,
                    "label": "Two-point %",
                    "value_text": "55.7%",
                    "weight": 0.26,
                    "confidence": None,
                },
            ]
        ),
        "badges": pd.DataFrame(
            [
                {
                    **KEY,
                    "badge": "Elite Half-Court Offense",
                    "percentile": 93.1,
                    "kind": "performance",
                    "side": "high",
                    "family_label": "Strengths",
                    "card": "offense",
                    "description": "d",
                    "provisional": False,
                },
                {
                    **KEY,
                    "badge": "Track Meet",
                    "percentile": 86.2,
                    "kind": "style",
                    "side": "high",
                    "family_label": "Style",
                    "card": "pace_transition",
                    "description": "d",
                    "provisional": True,
                },
            ]
        ),
        "style_dna": pd.DataFrame(
            [{**KEY, "code": "TMP", "percentile": 86.2, "label": "Pace", "position": 0}]
        ),
        "verdicts": pd.DataFrame(
            [
                {
                    **KEY,
                    "label": "Offensive rating",
                    "value_text": "118.4",
                    "rank": 2,
                    "n_teams": 30,
                    "side": "good",
                    "confidence": "high",
                },
                {
                    **KEY,
                    "label": "Steals",
                    "value_text": "6.8",
                    "rank": 29,
                    "n_teams": 30,
                    "side": "bad",
                    "confidence": None,
                },
                {
                    **KEY,
                    "label": "Blocks",
                    "value_text": "3.6",
                    "rank": 30,
                    "n_teams": 30,
                    "side": "bad",
                    "confidence": None,
                },
            ]
        ),
    }


def test_team_page_shapes_one_team_season() -> None:
    page = team_page(tables(), "2026-27", 1)
    assert page["team"]["record"] == "20–5" and page["team"]["net"] == "+10.9"
    assert page["team"]["header"] == "#1E2329"
    assert (page["team"]["overall"], page["team"]["overall_rank"]) == (79, 1)
    assert page["team"]["archetypes"][0]["detail"] == (
        "Plays fast. Match 84% with the profile; next closest: Five-Out Motion."
    )
    offense = page["cards"][0]
    assert [s["code"] for s in offense["stats"]] == ["2PT", "ORB"]
    assert offense["stats"][0]["weight"] == 26
    assert [s["low"] for s in offense["stats"]] == [False, True]
    # A card shows only its own badges; style badges point to the Style DNA radar.
    assert [c["name"] for c in offense["chips"]] == ["Elite Half-Court Offense"]
    assert [b["card"] for b in page["badges"]] == ["offense", "dna"]
    assert page["badges"][1]["provisional"] is True
    # Worst first in "Struggles with".
    assert [v["rank"] for v in page["verdicts"]["bad"]] == [30, 29]
    assert page["verdicts"]["good"][0]["width"] == 97


def test_league_page_lists_every_team_with_its_ratings() -> None:
    data = tables()
    data["badges"].loc[1, "kind"] = "performance"
    data["badges"].loc[1, "side"] = "low"
    page = league_page(data, "2026-27")
    assert [c["code"] for c in page["columns"]] == ["OFF"]
    row = page["rows"][0]
    assert row["ratings"] == {"offense": 73}
    assert (row["off"], row["def"]) == ("Motion Offense", "Balanced")
    assert (row["up"], row["down"]) == (1, 1)


def card(key: str, rating, stats: list[tuple[str, int, str]]) -> dict:
    return {
        "key": key,
        "name": key.title(),
        "rating": rating,
        "stats": [{"label": label, "value": value, "text": text} for label, value, text in stats],
    }


def test_matchup_edges_count_each_stat_once_and_keep_clear_gaps() -> None:
    first = {
        "cards": [
            card("offense", 73, [("ORB", 60, "31%"), ("3P%", 52, "34%")]),
            card("physical", 82, [("ORB", 60, "31%"), ("FT%", 71, "80%")]),
            card("roster", None, [("Youth", 90, "24.1")]),
        ]
    }
    second = {
        "cards": [
            card("offense", 91, [("ORB", 78, "36%"), ("3P%", 83, "39%")]),
            card("physical", 83, [("ORB", 78, "36%"), ("FT%", 68, "78%")]),
            card("roster", None, [("Youth", 10, "29.0")]),
        ]
    }
    edges = matchup_edges(first, second)
    assert [e["label"] for e in edges["second"]] == ["3P%", "ORB"]  # ORB once, biggest first
    assert edges["second"][0] == {
        "label": "3P%",
        "card": "Offense",
        "gap": 31,
        "own": "39%",
        "other": "34%",
    }
    assert edges["first"] == []  # FT% +3 is below the 6-point minimum; roster is context


def test_methodology_page_reads_the_configuration() -> None:
    data = tables()
    data["rating_weights"] = pd.DataFrame(
        [
            {
                "season": "2026-27",
                "metric": "two_point_pct",
                "label": "Two-point %",
                "weight": 0.13,
                "trained_on": "2023-24,2024-25,2025-26",
            },
            {
                "season": "2026-27",
                "metric": "pace",
                "label": "Pace",
                "weight": 0.001,
                "trained_on": "2023-24,2024-25,2025-26",
            },
        ]
    )
    page = methodology_page(METHODOLOGY, data, "2026-27")
    assert len(page["dimensions"]) == 6
    offense = next(c for c in page["cards"] if c["name"] == "Offense")
    assert offense["fit"] == 0.95 and offense["stats"][0]["code"] == "2PT"
    assert page["rating"]["weights"] == [{"label": "Two-point %", "weight": 13}]  # < 1% hidden
    assert page["rating"]["trained_on"] == ["2023-24", "2024-25", "2025-26"]
    offensive = page["archetypes"]["offensive"]
    bully = next(p for p in offensive["profiles"] if p["name"] == "Bully Ball")
    assert bully["targets"] == {"PHY": 80, "RIM": 80, "3PT": 20}
    assert next(p for p in offensive["profiles"] if p["name"] == "Run & Move")["share"] == 0
    assert offensive["profiles"][0]["share"] == 0 and "Motion Offense" not in offensive


def test_every_team_has_an_original_emblem(tmp_path) -> None:
    assert set(LOGO_FILES) == set(TEAM_COLORS)
    uri = logo("SAS")
    assert uri is not None and uri.startswith("data:image/png;base64,")
    assert logo("SAS", pixels=64) != uri  # smaller version for the League page
    assert logo("XXX") is None
    assert logo("SAS", directory=tmp_path) is None  # missing file: the page falls back to text


def test_a_replaced_logo_file_is_picked_up(tmp_path) -> None:
    from PIL import Image

    path = tmp_path / f"{LOGO_FILES['SAS']}.png"
    Image.new("RGBA", (40, 20), (255, 0, 0, 255)).save(path)
    first = logo("SAS", directory=tmp_path)
    Image.new("RGBA", (40, 20), (0, 0, 255, 255)).save(path)
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000))
    assert logo("SAS", directory=tmp_path) != first  # not served from a stale cache

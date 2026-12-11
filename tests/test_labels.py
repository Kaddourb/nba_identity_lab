"""Archetypes (closest profile, fallback, evidence) and badges, and their schema checks."""

import copy
from pathlib import Path

import pandas as pd
import pytest
import yaml
from pydantic import ValidationError

from nba_identity_lab.engine.labels import assign_archetypes, assign_badges
from nba_identity_lab.methodology import Methodology, load_methodology

CONFIG = Path(__file__).parents[1] / "config" / "methodology.yaml"
METHODOLOGY = load_methodology(CONFIG)

CREATION = "offensive_identity.shot_creation"
BALL = "ball_movement.style"
THREE = "offensive_identity.three_point_volume"


def team(team_id: int, **pcts: float) -> dict:
    """A team-season with every percentile at 50 except the ones given."""
    keys = [*METHODOLOGY.score_kinds(), *METHODOLOGY.metrics]
    row = dict.fromkeys(keys, 50.0) | {"season": "2025-26", "team_id": team_id}
    return row | {key.replace("__", "."): value for key, value in pcts.items()}


def offensive(*teams: dict) -> dict[int, dict]:
    result = assign_archetypes(pd.DataFrame(teams), METHODOLOGY)
    off = result[result.family == "offensive"]
    return {r.team_id: r._asdict() for r in off.itertuples()}


PHY, RIM = "physicality_rebounding.style", "offensive_identity.rim_pressure"


def pct(**values: float) -> dict:
    return {key.replace(".", "__"): v for key, v in values.items()}


def test_closest_profile_wins_with_match_and_runner_up() -> None:
    houston = team(1, **pct(**{PHY: 97, RIM: 72, THREE: 14}))
    result = offensive(houston)[1]
    assert result["archetype"] == "Bully Ball"
    # Distance on the profile's own axes: gaps (17, 8, 6) -> RMS 11.4 -> match 88.6.
    assert result["match"] == 88.6
    assert result["runner_up"] is not None and result["runner_up_match"] < result["match"]
    assert result["evidence"] == (
        "physicality_rebounding.style = 97 (target 80); "
        "offensive_identity.rim_pressure = 72 (target 80); "
        "offensive_identity.three_point_volume = 14 (target 20)"
    )
    assert result["targets"].split(",") == [PHY, RIM, THREE]


def test_fallback_only_without_a_marked_trait() -> None:
    neutral = team(1, **pct(**{BALL: 69, CREATION: 31}))  # inside the 30-70 band
    marked = team(2, **pct(**{BALL: 71}))  # one axis outside is enough
    result = offensive(neutral, marked)
    assert result[1]["archetype"] == "Balanced" and pd.isna(result[1]["match"])
    assert "(all within 30-70)" in result[1]["evidence"]
    assert result[2]["archetype"] != "Balanced"


def test_profiles_with_missing_inputs_are_skipped() -> None:
    result = offensive(team(1, **pct(**{PHY: float("nan"), BALL: 15, CREATION: 85})))[1]
    # Bully Ball and Heliocentric need physicality: the closest computable profile wins.
    assert result["archetype"] not in ("Bully Ball", "Heliocentric")


def test_badges_at_both_extremes_only() -> None:
    wide = pd.DataFrame(
        [
            team(1, pace_transition__style=85),
            team(2, pace_transition__style=15),
            team(3, pace_transition__style=84),
        ]
    )
    wide.columns = [c.replace("__", ".") for c in wide.columns]
    badges = assign_badges(wide, METHODOLOGY)
    tempo = badges[badges.score == "pace_transition.style"]
    assert tempo.set_index("team_id")["badge"].to_dict() == {
        1: "Track Meet",
        2: "Half-Court Grinders",
    }


@pytest.fixture
def raw() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def invalid(raw: dict, change) -> None:
    data = copy.deepcopy(raw)
    change(data)
    with pytest.raises(ValidationError):
        Methodology.model_validate(data)


def test_archetypes_use_style_only(raw) -> None:
    def use_performance(d):
        d["archetypes"]["offensive"]["axes"].append("offensive_identity.performance")

    def use_context(d):
        d["archetypes"]["offensive"]["axes"].append("team_structure.continuity")

    invalid(raw, use_performance)
    invalid(raw, use_context)


def test_badge_family_kind_must_match(raw) -> None:
    def style_badge_on_performance(d):
        d["badges"]["style"]["items"].append(
            {"score": "defensive_identity.performance", "high": "x", "low": "y"}
        )

    invalid(raw, style_badge_on_performance)


def test_profiles_are_checked(raw) -> None:
    def target_outside_axes(d):
        d["archetypes"]["defensive"]["profiles"][0]["targets"]["pace_transition.style"] = 50

    def target_not_a_percentile(d):
        d["archetypes"]["defensive"]["profiles"][0]["targets"]["defensive_identity.pressure"] = 120

    def band_not_around_50(d):
        d["archetypes"]["defensive"]["neutral_band"] = [55, 70]

    invalid(raw, target_outside_axes)
    invalid(raw, target_not_a_percentile)
    invalid(raw, band_not_around_50)

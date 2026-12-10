"""Archetypes and badges: rule order, fallback, thresholds, evidence, and schema checks."""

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


def offensive(*teams: dict) -> dict[int, tuple[str, str]]:
    result = assign_archetypes(pd.DataFrame(teams), METHODOLOGY)
    off = result[result.family == "offensive"]
    return {r.team_id: (r.archetype, r.evidence) for r in off.itertuples()}


def test_first_matching_rule_wins_and_fallback() -> None:
    result = offensive(
        team(
            1,
            **{
                CREATION.replace(".", "__"): 90,
                BALL.replace(".", "__"): 20,
                THREE.replace(".", "__"): 95,
            },
        ),
        team(2, **{THREE.replace(".", "__"): 95}),
        team(3),
    )
    assert result[1][0] == "Heliocentric"  # rule 1 beats Three-Point Barrage (rule 4)
    assert result[2][0] == "Three-Point Barrage"
    assert result[3] == ("Balanced", "no rule matched")


def test_evidence_states_values_and_thresholds() -> None:
    result = offensive(team(1, **{CREATION.replace(".", "__"): 90, BALL.replace(".", "__"): 20}))
    assert result[1][1] == (
        "offensive_identity.shot_creation = 90 (>= 65); ball_movement.style = 20 (<= 40)"
    )


def test_bounds_are_inclusive_and_missing_values_never_match() -> None:
    edge = team(1, **{CREATION.replace(".", "__"): 65, BALL.replace(".", "__"): 40})
    missing = team(2, **{CREATION.replace(".", "__"): float("nan"), BALL.replace(".", "__"): 0})
    result = offensive(edge, missing)
    assert result[1][0] == "Heliocentric"
    assert result[2][0] != "Heliocentric"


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
        d["archetypes"]["offensive"]["rules"][0]["all"].append(
            {"score": "offensive_identity.performance", "min": 50}
        )

    def use_context(d):
        d["archetypes"]["offensive"]["rules"][0]["all"].append(
            {"metric": "minutes_weighted_age", "min": 50}
        )

    invalid(raw, use_performance)
    invalid(raw, use_context)


def test_badge_family_kind_must_match(raw) -> None:
    def style_badge_on_performance(d):
        d["badges"]["style"]["items"].append(
            {"score": "defensive_identity.performance", "high": "x", "low": "y"}
        )

    invalid(raw, style_badge_on_performance)


def test_conditions_need_a_known_target_and_a_bound(raw) -> None:
    rule = ["archetypes", "offensive", "rules", 0, "all"]

    def at(d):
        node = d
        for key in rule:
            node = node[key]
        return node

    invalid(raw, lambda d: at(d).append({"score": "nope.style", "min": 50}))
    invalid(raw, lambda d: at(d).append({"score": BALL}))
    invalid(raw, lambda d: at(d).append({"score": BALL, "metric": "pace", "min": 1}))

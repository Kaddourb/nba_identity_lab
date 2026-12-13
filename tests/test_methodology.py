import copy
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from nba_identity_lab.methodology import Methodology, load_methodology

CONFIG = Path(__file__).parents[1] / "config" / "methodology.yaml"


@pytest.fixture
def raw() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def test_project_methodology_is_valid() -> None:
    methodology = load_methodology(CONFIG)
    assert "pace_transition" in methodology.dimensions


def invalid(raw: dict, change) -> None:
    data = copy.deepcopy(raw)
    change(data)
    with pytest.raises(ValidationError):
        Methodology.model_validate(data)


def test_style_and_performance_never_mix(raw) -> None:
    def put_performance_in_style(d):
        d["dimensions"]["pace_transition"]["style"] = {"pace": 0.5, "transition_ppp": 0.5}

    invalid(raw, put_performance_in_style)


def test_weights_are_relative_and_positive(raw) -> None:
    ball = load_methodology(CONFIG).dimensions["ball_movement"]
    assert ball.normalized("style") == pytest.approx(
        {"passes": 1 / 3, "potential_assists": 1 / 3, "seconds_per_touch": 1 / 3}
    )
    invalid(raw, lambda d: d["dimensions"]["pace_transition"]["style"].update(pace=0))


def test_per_must_be_known(raw) -> None:
    invalid(raw, lambda d: d["metrics"]["passes"]["source"].update(per="per_game"))


def test_unknown_metric_or_table_is_rejected(raw) -> None:
    invalid(raw, lambda d: d["dimensions"]["pace_transition"]["evidence"].append("nope"))
    invalid(raw, lambda d: d["metrics"]["pace"]["source"].update(table="nope"))


def test_a_metric_cannot_be_scored_and_evidence(raw) -> None:
    invalid(raw, lambda d: d["dimensions"]["pace_transition"]["evidence"].append("pace"))


def test_facets_are_scored_separately(raw) -> None:
    offense = load_methodology(CONFIG).dimensions["offensive_identity"]
    scores = offense.style_scores()
    assert set(scores) == {"three_point_volume", "rim_pressure", "shot_creation"}
    assert scores["shot_creation"] == pytest.approx(
        {"isolation_frequency": 0.5, "pull_up_share": 0.5}
    )


def test_style_and_facets_are_exclusive(raw) -> None:
    invalid(raw, lambda d: d["dimensions"]["offensive_identity"].update(style={"drives": 1}))
    invalid(raw, lambda d: d["dimensions"]["ball_movement"].pop("style"))


def test_a_metric_is_scored_in_one_dimension_only(raw) -> None:
    def score_pace_twice(d):
        d["dimensions"]["ball_movement"]["style"]["pace"] = 1

    invalid(raw, score_pace_twice)


def test_context_dimension_has_indicators_only(raw) -> None:
    structure = load_methodology(CONFIG).dimensions["team_structure"]
    assert structure.is_context
    assert set(structure.scored_metrics().values()) == {"context"}
    invalid(raw, lambda d: d["dimensions"]["team_structure"].update(performance={"pace": 1}))
    invalid(raw, lambda d: d["dimensions"]["team_structure"].update(indicators=[]))


def test_context_metrics_never_enter_scores(raw) -> None:
    def score_age_as_style(d):
        d["dimensions"]["ball_movement"]["style"]["minutes_weighted_age"] = 1

    invalid(raw, score_age_as_style)


def test_identity_dimension_needs_performance(raw) -> None:
    invalid(raw, lambda d: d["dimensions"]["ball_movement"].pop("performance"))


def test_typos_in_keys_are_rejected(raw) -> None:
    invalid(raw, lambda d: d["metrics"]["pace"].update(wieght=1))


def test_cards_scale_and_tiers() -> None:
    cards = load_methodology(CONFIG).cards
    assert cards is not None
    assert cards.rating(0) == 60
    assert cards.rating(10) == 99 and cards.rating(-10) == 1
    assert [cards.tier(r) for r in (75, 74, 65, 64)] == ["gold", "silver", "silver", "bronze"]
    assert not cards.items["roster"].rated
    assert sum(cards.items["offense"].weights().values()) == pytest.approx(1)


def test_rated_card_needs_every_weight(raw) -> None:
    def drop_a_weight(d):
        d["cards"]["items"]["offense"]["stats"][0].pop("weight")

    invalid(raw, drop_a_weight)


def test_card_rating_never_uses_context(raw) -> None:
    def add_context(d):
        d["cards"]["items"]["offense"]["stats"].append(
            {"metric": "continuity", "code": "CON", "weight": 0.1}
        )

    invalid(raw, add_context)


def test_card_weights_respect_min_weight(raw) -> None:
    def tiny_weight(d):
        d["cards"]["items"]["defense"]["stats"][-1]["weight"] = 0.001

    invalid(raw, tiny_weight)


def test_card_metric_must_exist(raw) -> None:
    def unknown(d):
        d["cards"]["items"]["passing"]["stats"][0]["metric"] = "nope"

    invalid(raw, unknown)

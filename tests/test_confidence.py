import pandas as pd
import pytest

from nba_identity_lab.engine.confidence import interpolate, mark_provisional, score_confidence
from nba_identity_lab.methodology import Confidence, Methodology

CURVE = {10: 0.5, 20: 0.7, 30: 0.8, 41: 0.9}


def test_interpolation_between_cutoffs_and_to_season_end() -> None:
    assert interpolate(CURVE, 20) == pytest.approx(0.7)
    assert interpolate(CURVE, 25) == pytest.approx(0.75)
    assert interpolate(CURVE, 5) == pytest.approx(0.5)  # before 10 games: the 10-game value
    assert interpolate(CURVE, 82) == pytest.approx(1.0)  # season end: final
    assert interpolate(CURVE, 61.5) == pytest.approx(0.95)


def test_levels() -> None:
    confidence = Confidence(high=0.85, medium=0.70)
    assert [confidence.level(r) for r in (0.85, 0.84, 0.70, 0.69)] == [
        "high",
        "medium",
        "medium",
        "low",
    ]
    with pytest.raises(ValueError):
        Confidence(high=0.7, medium=0.8)


def test_current_season_only_and_provisional_labels() -> None:
    methodology = Methodology.model_validate(
        {
            "version": 1,
            "normalization": {"scope": "season", "score": "zscore", "display": "percentile"},
            "metrics": {},
            "dimensions": {},
            "confidence": {"high": 0.85, "medium": 0.70},
        }
    )
    reliability = pd.DataFrame(
        [
            ("score", "tempo", "style", g, r, "observed", g)
            for g, r in {10: 0.8, 20: 0.9, 30: 0.95, 41: 0.97}.items()
        ]
        + [
            ("score", "tempo", "performance", g, r, "observed", g)
            for g, r in {10: 0.3, 20: 0.4, 30: 0.5, 41: 0.6}.items()
        ],
        columns=["kind", "dimension", "name", "games", "r", "method", "games_actual"],
    )
    games = pd.DataFrame(
        [("2026-27", 1, 22), ("2025-26", 1, 82)], columns=["season", "team_id", "gp"]
    )
    conf = score_confidence(games, reliability, methodology, "2026-27")
    assert set(conf["season"]) == {"2026-27"}
    levels = conf.set_index("target")["level"].to_dict()
    assert levels == {"tempo.style": "high", "tempo.performance": "low"}

    badges = pd.DataFrame(
        [
            ("2026-27", 1, "Track Meet", "tempo.style"),
            ("2026-27", 1, "Elite Transition", "tempo.performance"),
            ("2025-26", 1, "Elite Transition", "tempo.performance"),
        ],
        columns=["season", "team_id", "badge", "score"],
    )
    marked = mark_provisional(badges, conf, "score")
    assert marked["provisional"].tolist() == [False, True, False]  # past seasons are final

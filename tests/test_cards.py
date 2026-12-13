from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nba_identity_lab.engine.cards import card_ratings, card_stats
from nba_identity_lab.engine.scoring import standardize
from nba_identity_lab.methodology import load_methodology

METHODOLOGY = load_methodology(Path(__file__).parents[1] / "config" / "methodology.yaml")
CARDS = METHODOLOGY.cards
assert CARDS is not None
CARD_METRICS = sorted({s.metric for card in CARDS.items.values() for s in card.stats})


@pytest.fixture
def values() -> pd.DataFrame:
    """Eight synthetic teams over two seasons, a random value for every card metric."""
    rng = np.random.default_rng(7)
    rows = [
        (season, team, metric, float(rng.normal(50, 10)))
        for season in ("2025-26", "2026-27")
        for team in range(8)
        for metric in CARD_METRICS
    ]
    return standardize(pd.DataFrame(rows, columns=["season", "team_id", "metric", "value"]))


def test_stat_rating_reads_the_card_direction(values) -> None:
    stats = card_stats(values, METHODOLOGY)
    o2p = stats[(stats.card == "defense") & (stats.code == "O2P")].iloc[0]
    assert o2p.direction == -1
    assert o2p.display == CARDS.rating(-o2p.z)


def test_card_rating_is_the_restandardized_weighted_composite(values) -> None:
    stats = card_stats(values, METHODOLOGY)
    ratings = card_ratings(stats, METHODOLOGY)
    offense = stats[(stats.card == "offense") & (stats.season == "2026-27")]
    composite = (offense.weight * offense.direction * offense.z).groupby(offense.team_id).sum()
    z = (composite - composite.mean()) / composite.std()
    got = ratings[(ratings.card == "offense") & (ratings.season == "2026-27")]
    assert list(got.set_index("team_id").rating) == [CARDS.rating(v) for v in z]
    best = got.loc[got.rating.idxmax()]
    assert best["rank"] == 1 and best.tier == CARDS.tier(int(best.rating))


def test_card_with_a_missing_stat_is_unrated(values) -> None:
    missing = (values.metric == "steals") & (values.team_id == 0) & (values.season == "2026-27")
    stats = card_stats(values[~missing], METHODOLOGY)
    ratings = card_ratings(stats, METHODOLOGY).set_index(["season", "team_id", "card"])
    assert pd.isna(ratings.loc[("2026-27", 0, "pace_transition"), "rating"])
    assert pd.notna(ratings.loc[("2026-27", 0, "offense"), "rating"])
    assert pd.notna(ratings.loc[("2025-26", 0, "pace_transition"), "rating"])


def test_roster_card_shows_percentiles_and_youth(values) -> None:
    stats = card_stats(values, METHODOLOGY)
    youth = stats[(stats.card == "roster") & (stats.code == "YTH")]
    assert list(youth.display) == list((100 - youth.percentile).round())
    ratings = card_ratings(stats, METHODOLOGY)
    roster = ratings[ratings.card == "roster"]
    assert not roster.rated.any() and roster.rating.isna().all()

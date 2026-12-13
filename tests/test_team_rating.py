from pathlib import Path

import numpy as np
import pandas as pd

from nba_identity_lab.engine.cards import card_stats
from nba_identity_lab.engine.scoring import standardize
from nba_identity_lab.engine.team_rating import nonnegative_ridge, team_ratings, training_seasons
from nba_identity_lab.methodology import load_methodology

METHODOLOGY = load_methodology(Path(__file__).parents[1] / "config" / "methodology.yaml")
SEASONS = [f"20{y}-{y + 1}" for y in range(16, 22)]  # 2016-17 ... 2021-22
METRICS = sorted({s.metric for c in METHODOLOGY.cards.items.values() for s in c.stats})


def test_training_window_never_includes_the_rated_season() -> None:
    assert training_seasons("2020-21", SEASONS, 3) == ["2017-18", "2018-19", "2019-20"]
    # First seasons: the earliest other seasons.
    assert training_seasons("2016-17", SEASONS, 3) == ["2017-18", "2018-19", "2019-20"]


def test_nonnegative_ridge_drops_harmful_stats() -> None:
    rng = np.random.default_rng(1)
    x = rng.normal(size=(200, 2))
    y = 2 * x[:, 0] - 1 * x[:, 1]
    beta = nonnegative_ridge(x, y, ridge=1)
    assert beta[0] > 1.5 and beta[1] == 0


def synthetic() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Twelve teams a season; winning follows two-point % only."""
    rng = np.random.default_rng(3)
    rows, wins = [], []
    for season in SEASONS:
        for team in range(12):
            values = {m: rng.normal() for m in METRICS}
            rows += [(season, team, m, v) for m, v in values.items()]
            wins.append((season, team, 0.5 + 0.1 * values["two_point_pct"]))
    values = standardize(pd.DataFrame(rows, columns=["season", "team_id", "metric", "value"]))
    return card_stats(values, METHODOLOGY), pd.DataFrame(
        wins, columns=["season", "team_id", "w_pct"]
    )


def test_weights_follow_what_wins_and_ratings_rank_teams() -> None:
    stats, wins = synthetic()
    ratings, weights = team_ratings(stats, wins, METHODOLOGY)
    top = weights[weights.season == "2021-22"].sort_values("weight").iloc[-1]
    assert top.metric == "two_point_pct" and top.weight > 0.5
    assert top.trained_on == "2018-19,2019-20,2020-21"
    season = ratings[ratings.season == "2021-22"]
    best = season.loc[season.composite.idxmax()]
    assert best["rank"] == 1 and best.rating > 60
    assert weights.groupby("season").weight.sum().round(6).eq(1).all()


def test_team_missing_a_stat_is_not_rated() -> None:
    stats, wins = synthetic()
    stats = stats[
        ~((stats.team_id == 0) & (stats.season == "2021-22") & (stats.metric == "steals"))
    ]
    ratings, _ = team_ratings(stats, wins, METHODOLOGY)
    row = ratings[(ratings.team_id == 0) & (ratings.season == "2021-22")].iloc[0]
    assert pd.isna(row.rating)

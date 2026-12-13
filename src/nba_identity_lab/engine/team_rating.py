"""Overall team rating (decision #29).

1. Each stat of the rated cards is read in its card's direction (``direction x z``, z within the
   season); a stat on two cards counts once.
2. For a season S, stat weights come from a non-negative ridge regression of the within-season
   win% z-score on those stats, fitted on the ``window`` seasons before S (on the first seasons,
   the earliest ``window`` other seasons). A team never weighs its own season.
3. The composite (weighted sum, weights scaled to sum to 1) is divided by its standard deviation
   over the ``reference`` seasons, a fixed number, then put on the card scale (center + spread x
   that, bounded to [1, 99]). No re-standardization per season: no team is forced to 99.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from nba_identity_lab.methodology import Methodology

KEYS = ["season", "team_id"]
RATING_COLUMNS = [*KEYS, "composite", "rating", "rank"]
WEIGHT_COLUMNS = ["season", "metric", "weight", "trained_on"]


def nonnegative_ridge(x: np.ndarray, y: np.ndarray, ridge: float) -> np.ndarray:
    """Least squares with an L2 penalty and coefficients >= 0 (drops the most negative)."""
    k = x.shape[1]
    xa = np.vstack([x, np.sqrt(ridge) * np.eye(k)])
    ya = np.concatenate([y, np.zeros(k)])
    keep = list(range(k))
    beta = np.zeros(0)
    while keep:
        beta, *_ = np.linalg.lstsq(xa[:, keep], ya, rcond=None)
        if (beta >= 0).all():
            break
        keep.pop(int(np.argmin(beta)))
    full = np.zeros(k)
    full[keep] = beta
    return full


def stat_matrix(stats: pd.DataFrame) -> pd.DataFrame:
    """One row per team-season, one column per rated-card stat, valued ``direction x z``."""
    rated = stats[stats["weight"].notna()]
    signed = rated.assign(dz=rated["direction"] * rated["z"])
    return signed.pivot_table(index=KEYS, columns="metric", values="dz", aggfunc="first")


def training_seasons(season: str, seasons: list[str], window: int) -> list[str]:
    """The ``window`` seasons before ``season``; on the first seasons, the earliest others."""
    before = [s for s in seasons if s < season][-window:]
    if len(before) == window:
        return before
    return [s for s in seasons if s != season][:window]


def team_ratings(
    stats: pd.DataFrame, wins: pd.DataFrame, methodology: Methodology
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ratings per team-season and the stat weights used for each season."""
    config = methodology.team_rating
    if config is None or stats.empty:
        return pd.DataFrame(columns=RATING_COLUMNS), pd.DataFrame(columns=WEIGHT_COLUMNS)
    matrix = stat_matrix(stats)
    data = matrix.join(wins.set_index(KEYS)["w_pct"].astype(float), how="inner")
    if data.empty:
        return pd.DataFrame(columns=RATING_COLUMNS), pd.DataFrame(columns=WEIGHT_COLUMNS)
    season_of = data.index.get_level_values("season")
    grouped = data.groupby(level="season")["w_pct"]
    data["win_z"] = (data["w_pct"] - grouped.transform("mean")) / grouped.transform("std")
    metrics = list(matrix.columns)
    complete = data.dropna(subset=metrics)
    seasons = sorted(set(season_of))

    composites, weight_rows = [], []
    for season in seasons:
        train = complete[
            complete.index.get_level_values("season").isin(
                training_seasons(
                    season, sorted(set(complete.index.get_level_values("season"))), config.window
                )
            )
        ]
        beta = nonnegative_ridge(train[metrics].to_numpy(), train["win_z"].to_numpy(), config.ridge)
        weights = beta / beta.sum() if beta.sum() > 0 else beta
        trained_on = ",".join(sorted(set(train.index.get_level_values("season"))))
        weight_rows += [
            (season, m, float(w), trained_on) for m, w in zip(metrics, weights, strict=True)
        ]
        own = data[season_of == season][metrics]
        # A team missing a stat is not rated (decision #21).
        composites.append((own * weights).sum(axis=1, min_count=len(metrics)).rename("composite"))

    result = pd.concat(composites).reset_index()
    first, last = config.reference
    reference = result[(result["season"] >= first) & (result["season"] <= last)]["composite"]
    scale = reference.std()
    result["rating"] = (
        (result["composite"] / scale)
        .map(lambda z: config.rating(z) if pd.notna(z) else pd.NA)
        .astype("Int64")
    )
    result["rank"] = (
        result.groupby("season")["composite"].rank(ascending=False, method="min").astype("Int64")
    )
    return result[RATING_COLUMNS], pd.DataFrame(weight_rows, columns=WEIGHT_COLUMNS)

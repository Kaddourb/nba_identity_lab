"""Team-page card ratings (decision #27), computed from ``marts.metric_values``.

Rated card, for each team-season:

1. each stat is read in the card's direction: ``direction x z`` (z within the season);
2. its stat rating is ``center + spread x direction x z``, bounded to [1, 99];
3. the card composite is the weighted sum of ``direction x z``, re-standardized within the season,
   and the card rating is ``center + spread x`` that, bounded to [1, 99], with its tier.

A card needs all its stats: if one is missing, the card is left unrated (decision #21).
The context card (Roster) has no rating: each stat is shown as its season percentile, or
``100 - percentile`` when ``direction`` is -1 (Youth instead of age).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from nba_identity_lab.methodology import Methodology

KEYS = ["season", "team_id"]

STAT_COLUMNS = [
    *KEYS,
    "card",
    "position",
    "metric",
    "code",
    "direction",
    "weight",
    "value",
    "z",
    "percentile",
    "display",
]
CARD_COLUMNS = [*KEYS, "card", "label", "rated", "rating", "tier", "rank"]


def card_stats(values: pd.DataFrame, methodology: Methodology) -> pd.DataFrame:
    """One row per team-season, card and stat, with the number shown on the card."""
    cards = methodology.cards
    if cards is None:
        return pd.DataFrame(columns=STAT_COLUMNS)
    layout = pd.DataFrame(
        [
            (name, i, s.metric, s.code, s.direction, card.weights()[i] if card.rated else None)
            for name, card in cards.items.items()
            for i, s in enumerate(card.stats)
        ],
        columns=["card", "position", "metric", "code", "direction", "weight"],
    )
    rows = layout.merge(values[[*KEYS, "metric", "value", "z", "percentile"]], on="metric")
    rated = rows["card"].map({name: card.rated for name, card in cards.items.items()})
    signed_z = rows["direction"] * rows["z"]
    percentile = np.where(rows["direction"] == 1, rows["percentile"], 100 - rows["percentile"])
    rows["display"] = np.where(
        rated,
        signed_z.map(lambda z: cards.rating(z) if pd.notna(z) else np.nan),
        np.round(percentile),
    )
    return rows[STAT_COLUMNS].sort_values([*KEYS, "card", "position"], ignore_index=True)


def card_ratings(stats: pd.DataFrame, methodology: Methodology) -> pd.DataFrame:
    """One row per team-season and card: rating, tier and rank in the season (1 = best)."""
    cards = methodology.cards
    if cards is None or stats.empty:
        return pd.DataFrame(columns=CARD_COLUMNS)
    frames = []
    for name, card in cards.items.items():
        own = stats[stats["card"] == name]
        teams = own[KEYS].drop_duplicates().reset_index(drop=True)
        if card.rated:
            contribution = own.assign(c=own["weight"] * own["direction"] * own["z"])
            grouped = contribution.groupby(KEYS)["c"]
            # A missing stat leaves the card unrated rather than rated on part of its stats.
            complete = grouped.count() == len(card.stats)
            composite = grouped.sum().where(complete)
            season = composite.groupby(level="season")
            standardized = (composite - season.transform("mean")) / season.transform("std")
            teams = teams.merge(standardized.rename("z").reset_index(), on=KEYS, how="left")
            teams["rating"] = (
                teams["z"].map(lambda z: cards.rating(z) if pd.notna(z) else pd.NA).astype("Int64")
            )
            teams["tier"] = teams["rating"].map(
                lambda r: cards.tier(int(r)) if pd.notna(r) else None
            )
            teams["rank"] = (
                teams.groupby("season")["z"].rank(ascending=False, method="min").astype("Int64")
            )
        else:
            teams["rating"] = pd.Series(pd.NA, index=teams.index, dtype="Int64")
            teams["tier"] = None
            teams["rank"] = pd.Series(pd.NA, index=teams.index, dtype="Int64")
        teams["card"] = name
        teams["label"] = card.label
        teams["rated"] = card.rated
        frames.append(teams[CARD_COLUMNS])
    return pd.concat(frames, ignore_index=True).sort_values([*KEYS, "card"], ignore_index=True)

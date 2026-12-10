"""Confidence of every score and label of the season in progress (decisions #25, #26).

The reliability of a score after ``g`` games is read on its curve (``marts.reliability``):
linear interpolation between the measured cutoffs (10, 20, 30, 41 games), the 10-game value below
10 games, and a straight line from the 41-game value to 1 at the end of the season (82 games).
Completed seasons are final: reliability 1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from nba_identity_lab.methodology import Methodology

SEASON_GAMES = 82


def interpolate(curve: dict[int, float], games: float) -> float:
    """Reliability after ``games`` games, from the cutoffs measured on past seasons."""
    points = sorted(curve.items())
    xs = [g for g, _ in points] + [SEASON_GAMES]
    ys = [r for _, r in points] + [1.0]
    return float(np.interp(games, xs, ys))


def curves_by_target(reliability: pd.DataFrame) -> dict[str, dict[int, float]]:
    """Curves keyed like the labels' targets: ``<dimension>.<score>`` or a metric name."""
    out: dict[str, dict[int, float]] = {}
    for row in reliability.itertuples():
        target = f"{row.dimension}.{row.name}" if row.kind == "score" else str(row.name)
        out.setdefault(target, {})[int(row.games)] = float(row.r)
    return out


def score_confidence(
    games: pd.DataFrame,
    reliability: pd.DataFrame,
    methodology: Methodology,
    current_season: str,
) -> pd.DataFrame:
    """One row per team-season of the current season and target: games, r, level."""
    if methodology.confidence is None:
        raise ValueError("The methodology has no `confidence` section")
    curves = curves_by_target(reliability)
    current = games[games["season"] == current_season]
    rows = []
    for team in current.itertuples():
        for target, curve in curves.items():
            r = interpolate(curve, team.gp)
            level = methodology.confidence.level(r)
            rows.append((team.season, team.team_id, target, team.gp, r, level))
    return pd.DataFrame(rows, columns=["season", "team_id", "target", "games", "r", "level"])


def mark_provisional(
    labels: pd.DataFrame, confidence: pd.DataFrame, target_column: str
) -> pd.DataFrame:
    """Add ``provisional``: True when one of the label's targets has a low confidence.

    Completed seasons have no row in ``confidence``: their labels are final.
    """
    low = confidence[confidence["level"] == "low"]
    low_keys = set(zip(low["season"], low["team_id"], low["target"], strict=True))
    out = labels.copy()
    out["provisional"] = [
        any((season, team_id, target) in low_keys for target in str(targets).split(",") if target)
        for season, team_id, targets in zip(
            out["season"], out["team_id"], out[target_column], strict=True
        )
    ]
    return out

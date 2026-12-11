"""Estimate the stat weights of the rated cards (decision #27).

For each card, the card's production target is regressed on candidate stats with non-negative
coefficients (all variables are within-season z-scores, each stat read in the card's direction).
Stats whose share falls under ``cards.min_weight`` are dropped and the model is refitted. The
script prints the shares, the fit (R²) and a leave-one-season-out check, then the YAML block to
paste into ``config/methodology.yaml``.

Run after ``nba-identity-lab build`` (it reads ``marts.metric_values``)::

    uv run python scripts/estimate_card_weights.py
"""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd

from nba_identity_lab.methodology import load_methodology
from nba_identity_lab.settings import Paths, find_project_root

SEASONS = ("2016-17", "2025-26")  # hustle and tracking complete; past seasons only

# Production target of each card: SQL on staging, one value per team-season, and its direction.
TARGETS: dict[str, tuple[str, int]] = {
    "pace_transition": ("1.0 * mi.pts_fb / a.gp", 1),
    "passing": ("100.0 * p.ast_pts_created / (a.poss * p.gp / a.gp)", 1),
    "physicality": (
        "100.0 * (mi.pts_2nd_chance - mi.opp_pts_2nd_chance + b.ftm - o.opp_ftm) / a.poss",
        1,
    ),
    "offense": ("a.off_rating", 1),
    "defense": ("a.def_rating", -1),
}

# Candidate stats of each card, with the card's reading of each one (1 = more is better).
CANDIDATES: dict[str, dict[str, int]] = {
    "pace_transition": {
        "pace": 1,
        "transition_frequency": 1,
        "transition_ppp": 1,
        "steals": 1,
        "forced_turnovers": 1,
        "offensive_speed": 1,
    },
    "passing": {
        "passes": 1,
        "potential_assists": 1,
        "assists_per_pass": 1,
        "secondary_assists": 1,
        "turnover_rate": -1,
    },
    "physicality": {
        "offensive_rebound_rate": 1,
        "defensive_rebound_rate": 1,
        "free_throw_rate": 1,
        "free_throw_pct": 1,
        "fouls_allowed_rate": -1,
        "contested_offensive_rebounds": 1,
    },
    "offense": {
        "two_point_pct": 1,
        "three_point_pct": 1,
        "three_point_rate": 1,
        "turnover_rate": -1,
        "offensive_rebound_rate": 1,
        "free_throw_points_per_fga": 1,
    },
    "defense": {
        "opp_two_point_pct": -1,
        "opp_three_point_pct": -1,
        "opp_three_point_rate": -1,
        "forced_turnovers": 1,
        "defensive_rebound_rate": 1,
        "opp_free_throw_points_per_fga": -1,
    },
}

TARGET_SQL = """
SELECT a.season, a.team_id, {expressions}
FROM staging.team_advanced a
JOIN staging.team_base b USING (season, team_id)
JOIN staging.team_opponent o USING (season, team_id)
JOIN staging.team_misc mi USING (season, team_id)
JOIN staging.tracking_passing p USING (season, team_id)
WHERE a.season BETWEEN ? AND ?
"""


def nonnegative_fit(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Least squares with coefficients >= 0: drop the most negative stat until none is left."""
    keep = list(range(x.shape[1]))
    while True:
        beta, *_ = np.linalg.lstsq(x[:, keep], y, rcond=None)
        if (beta >= 0).all():
            break
        keep.pop(int(np.argmin(beta)))
    full = np.zeros(x.shape[1])
    full[keep] = beta
    return full


def zscore(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    grouped = frame.groupby("season")[columns]
    return (frame[columns] - grouped.transform("mean")) / grouped.transform("std")


def estimate(
    data: pd.DataFrame, target: str, stats: dict[str, int], min_weight: float
) -> tuple[dict[str, float], float, float]:
    """Shares of the kept stats, R² and mean leave-one-season-out correlation."""
    data = data.dropna(subset=[target, *stats])
    y = data[target].to_numpy()
    kept = dict(stats)
    while True:
        x = np.column_stack([data[m].to_numpy() * d for m, d in kept.items()])
        beta = nonnegative_fit(x, y)
        shares = beta / beta.sum()
        small = [m for m, s in zip(kept, shares, strict=True) if s < min_weight]
        if not small:
            break
        for metric in small:
            kept.pop(metric)
    r2 = 1 - ((y - x @ beta) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    seasons = data["season"].to_numpy()
    out_of_sample = []
    for season in np.unique(seasons):
        test = seasons == season
        fitted = nonnegative_fit(x[~test], y[~test])
        out_of_sample.append(np.corrcoef(x[test] @ fitted, y[test])[0, 1])
    weights = {m: float(s) for m, s in zip(kept, shares, strict=True) if s > 0}
    return weights, float(r2), float(np.mean(out_of_sample))


def main() -> None:
    paths = Paths(find_project_root())
    methodology = load_methodology(paths.methodology)
    assert methodology.cards is not None
    with duckdb.connect(str(paths.warehouse), read_only=True) as con:
        values = con.execute(
            "SELECT season, team_id, metric, z FROM marts.metric_values "
            "WHERE season BETWEEN ? AND ?",
            list(SEASONS),
        ).fetchdf()
        expressions = ", ".join(f"{sql} AS {card}" for card, (sql, _) in TARGETS.items())
        targets = con.execute(TARGET_SQL.format(expressions=expressions), list(SEASONS)).fetchdf()
    z = values.pivot_table(index=["season", "team_id"], columns="metric", values="z")
    target_z = zscore(targets, list(TARGETS)).mul([d for _, d in TARGETS.values()])
    data = z.join(
        pd.concat([targets[["season", "team_id"]], target_z], axis=1).set_index(
            ["season", "team_id"]
        )
    ).reset_index()

    for card, stats in CANDIDATES.items():
        weights, r2, oos = estimate(data, card, stats, methodology.cards.min_weight)
        print(f"\n{card}: R2 = {r2:.2f}, leave-one-season-out r = {oos:.2f}")
        for metric, weight in sorted(weights.items(), key=lambda item: -item[1]):
            direction = "" if stats[metric] == 1 else " (direction -1)"
            print(f"  {metric:32s} {weight:5.0%}{direction}")


if __name__ == "__main__":
    main()

"""Archetypes and badges from the methodology, applied to percentiles within the season.

Archetypes: the closest style profile (decision #30). Badges: thresholds on a score.
Every label carries its evidence: the percentiles that produced it and what they were compared to.
"""

from __future__ import annotations

import math

import pandas as pd

from nba_identity_lab.methodology import Methodology

TEAM_KEYS = ["season", "team_id"]


def percentiles(scores: pd.DataFrame, values: pd.DataFrame) -> pd.DataFrame:
    """Wide table: one row per team-season, one column per score id and per metric."""
    by_score = scores.assign(target=scores["dimension"] + "." + scores["score"])
    long = pd.concat(
        [
            by_score[[*TEAM_KEYS, "target", "percentile"]],
            values.rename(columns={"metric": "target"})[[*TEAM_KEYS, "target", "percentile"]],
        ],
        ignore_index=True,
    )
    return long.pivot_table(
        index=TEAM_KEYS, columns="target", values="percentile", dropna=False
    ).reset_index()


def _distance(record: dict, targets: dict[str, float]) -> float:
    """Root-mean-square gap between a team's percentiles and a profile's targets (NaN if any
    input is missing)."""
    gaps = [record.get(axis, math.nan) - target for axis, target in targets.items()]
    return math.sqrt(sum(g * g for g in gaps) / len(gaps))


def assign_archetypes(wide: pd.DataFrame, methodology: Methodology) -> pd.DataFrame:
    """One row per team-season and family: the closest profile (decision #30), its match
    (100 - distance), the runner-up, and the evidence (percentile vs target on each axis)."""
    rows = []
    for record in wide.to_dict("records"):
        for family_name, family in methodology.archetypes.items():
            values = [record.get(axis, math.nan) for axis in family.axes]
            low, high = family.neutral_band
            known = [v for v in values if not math.isnan(v)]
            scored = [(_distance(record, p.targets), p) for p in family.profiles]
            # Closest first; ties keep the configuration order (stable sort on distance only).
            distances = sorted(
                [(d, p) for d, p in scored if not math.isnan(d)], key=lambda pair: pair[0]
            )
            if not distances or all(low <= v <= high for v in known):
                # No marked trait (or no input): the fallback rests on every axis.
                evidence = (
                    "; ".join(f"{a} = {v:.0f}" for a, v in zip(family.axes, values, strict=True))
                    + f" (all within {low:g}-{high:g})"
                    if distances
                    else "missing inputs"
                )
                rows.append(
                    (
                        record["season"],
                        record["team_id"],
                        family_name,
                        family.fallback,
                        None,
                        None,
                        None,
                        evidence,
                        ",".join(family.axes),
                    )
                )
                continue
            (best_d, best), runner = distances[0], distances[1] if len(distances) > 1 else None
            evidence = "; ".join(
                f"{axis} = {record[axis]:.0f} (target {target:g})"
                for axis, target in best.targets.items()
            )
            rows.append(
                (
                    record["season"],
                    record["team_id"],
                    family_name,
                    best.name,
                    round(100 - best_d, 1),
                    runner[1].name if runner else None,
                    round(100 - runner[0], 1) if runner else None,
                    evidence,
                    ",".join(best.targets),
                )
            )
    columns = [
        *TEAM_KEYS,
        "family",
        "archetype",
        "match",
        "runner_up",
        "runner_up_match",
        "evidence",
        "targets",
    ]
    return pd.DataFrame(rows, columns=columns)


def assign_badges(wide: pd.DataFrame, methodology: Methodology) -> pd.DataFrame:
    """One row per badge earned: family, badge, score, percentile, side and threshold."""
    rows = []
    for family_name, family in methodology.badges.items():
        for item in family.items:
            if item.score not in wide:
                continue
            for record in wide[[*TEAM_KEYS, item.score]].dropna().to_dict("records"):
                pct = record[item.score]
                if pct >= family.high_threshold:
                    side, badge, threshold = "high", item.high, family.high_threshold
                elif pct <= family.low_threshold:
                    side, badge, threshold = "low", item.low, family.low_threshold
                else:
                    continue
                rows.append(
                    (
                        record["season"],
                        record["team_id"],
                        family_name,
                        badge,
                        item.score,
                        pct,
                        side,
                        threshold,
                    )
                )
    columns = [*TEAM_KEYS, "family", "badge", "score", "percentile", "side", "threshold"]
    return pd.DataFrame(rows, columns=columns)

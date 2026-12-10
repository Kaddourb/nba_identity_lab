"""Archetypes and badges: explicit rules from the methodology applied to percentiles.

Every label carries its evidence: the percentiles that triggered it and the thresholds they met.
"""

from __future__ import annotations

import math

import pandas as pd

from nba_identity_lab.methodology import Condition, Methodology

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


def _holds(cond: Condition, pct: float) -> bool:
    if pct is None or math.isnan(pct):
        return False
    if cond.min is not None and pct < cond.min:
        return False
    return not (cond.max is not None and pct > cond.max)


def _describe(cond: Condition, pct: float) -> str:
    bounds = []
    if cond.min is not None:
        bounds.append(f">= {cond.min:g}")
    if cond.max is not None:
        bounds.append(f"<= {cond.max:g}")
    return f"{cond.target} = {pct:.0f} ({' and '.join(bounds)})"


def assign_archetypes(wide: pd.DataFrame, methodology: Methodology) -> pd.DataFrame:
    """One row per team-season and family: archetype, rule order (0 = fallback), evidence."""
    rows = []
    for record in wide.to_dict("records"):
        for family_name, family in methodology.archetypes.items():
            archetype, order, evidence = family.fallback, 0, "no rule matched"
            # The fallback rests on every rule having failed: all their inputs count.
            targets = sorted({c.target for rule in family.rules for c in rule.all})
            for index, rule in enumerate(family.rules, start=1):
                pcts = [record.get(cond.target, float("nan")) for cond in rule.all]
                if all(_holds(c, p) for c, p in zip(rule.all, pcts, strict=True)):
                    archetype, order = rule.name, index
                    targets = [c.target for c in rule.all]
                    evidence = "; ".join(
                        _describe(c, p) for c, p in zip(rule.all, pcts, strict=True)
                    )
                    break
            rows.append(
                (
                    record["season"],
                    record["team_id"],
                    family_name,
                    archetype,
                    order,
                    evidence,
                    ",".join(targets),
                )
            )
    columns = [*TEAM_KEYS, "family", "archetype", "rule_order", "evidence", "targets"]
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

"""Season-relative scores, exactly as written in the methodology (decisions #11, #16, #19).

1. Each metric becomes a z-score within its season: (value - season mean) / season std (sample).
2. A style score, a facet score or a performance score is the weighted mean of sign x z-score of
   its metrics, with the methodology's relative weights scaled to sum to 1.
3. Every z-score and score is also shown as a percentile within the season: the share of the other
   teams below it (ties count half), from 0 to 100.

A score needs all its metrics: if one is missing for a team-season (e.g. hustle in 2015-16), the
score is left empty rather than computed from part of its inputs.
"""

from __future__ import annotations

import pandas as pd

from nba_identity_lab.methodology import Methodology

COMPONENT_COLUMNS = ["dimension", "score", "kind", "metric", "role", "weight", "sign"]


def percentile(values: pd.Series) -> pd.Series:
    """Share of the other teams of the season below each value (ties count half), 0-100."""
    n = values.notna().sum()
    if n < 2:
        return pd.Series(float("nan"), index=values.index)
    return (values.rank(method="average") - 1) / (n - 1) * 100


def standardize(values: pd.DataFrame) -> pd.DataFrame:
    """Add ``z`` and ``percentile`` to a long table of metric values, within each season."""
    out = values.copy()
    grouped = out.groupby(["season", "metric"])["value"]
    out["z"] = (out["value"] - grouped.transform("mean")) / grouped.transform("std")
    out["percentile"] = out.groupby(["season", "metric"])["value"].transform(percentile)
    out["n_teams"] = grouped.transform("count")
    return out


def components(methodology: Methodology) -> pd.DataFrame:
    """Which metric enters which score, with its normalized weight and sign: the "why" table.

    Evidence metrics are listed with role ``evidence`` and no weight.
    """
    rows = []
    for dim_name, dim in methodology.dimensions.items():
        if dim.is_context:
            for metric in dim.indicators or []:
                sign = methodology.metrics[metric].sign
                rows.append((dim_name, metric, "context", metric, "scored", 1.0, sign))
        else:
            for score_name, weights in dim.style_scores().items():
                for metric, weight in weights.items():
                    sign = methodology.metrics[metric].sign
                    rows.append((dim_name, score_name, "style", metric, "scored", weight, sign))
            for metric, weight in dim.normalized("performance").items():
                sign = methodology.metrics[metric].sign
                rows.append(
                    (dim_name, "performance", "performance", metric, "scored", weight, sign)
                )
        for metric in dim.evidence:
            m = methodology.metrics[metric]
            rows.append((dim_name, None, m.kind, metric, "evidence", None, m.sign))
    return pd.DataFrame(rows, columns=COMPONENT_COLUMNS)


def score(standardized: pd.DataFrame, parts: pd.DataFrame) -> pd.DataFrame:
    """One row per season, team, dimension and score: the weighted mean of sign x z.

    Context indicators are scores of a single metric (weight 1).
    """
    scored = parts[parts["role"] == "scored"]
    merged = scored.merge(standardized, on="metric")
    merged["contribution"] = merged["weight"] * merged["sign"] * merged["z"]
    keys = ["season", "team_id", "dimension", "score", "kind"]
    result = (
        merged.groupby(keys)
        .agg(value=("contribution", "sum"), available=("contribution", "count"))
        .reset_index()
    )
    # A metric can be missing as a NaN z-score *or* as no row at all (e.g. hustle in 2015-16):
    # compare with the number of metrics the score is defined with.
    expected = scored.groupby(["dimension", "score"]).size().rename("metrics").reset_index()
    result = result.merge(expected, on=["dimension", "score"])
    result["missing"] = result["metrics"] - result["available"]
    result.loc[result["missing"] > 0, "value"] = float("nan")
    result = result.drop(columns="available")
    result["percentile"] = result.groupby(["season", "dimension", "score"])["value"].transform(
        percentile
    )
    return result

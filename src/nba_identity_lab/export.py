"""Export the small, display-ready tables the Streamlit app reads (phase 4).

The app never reads the warehouse: it reads these Parquet files, a few hundred kilobytes in all,
so that it can later be deployed without the raw data. Every number comes from the ``marts``
schema; this module only joins, labels and formats.

* ``teams``: one row per team-season: name, record, net rating, archetypes, overall rating.
* ``cards`` and ``card_stats``: the team page's cards (decision #27).
* ``badges``: every badge with the card it belongs to and a generated description.
* ``style_dna``: the eight style axes (style scores and facets) as season percentiles.
* ``verdicts``: performance metrics in the league top 5 / bottom 5 (decision #28).
* ``rating_weights``: per season, the stat weights of the overall team rating (decision #29).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from nba_identity_lab.methodology import Methodology

VERDICT_SIZE = 5  # top 5 / bottom 5 of the league (decision #28)

# Short codes of the style axes on the radar, in display order.
STYLE_CODES = {
    "pace_transition.style": "TMP",
    "ball_movement.style": "BAL",
    "physicality_rebounding.style": "PHY",
    "offensive_identity.three_point_volume": "3PT",
    "offensive_identity.rim_pressure": "RIM",
    "offensive_identity.shot_creation": "ISO",
    "defensive_identity.shot_profile_allowed": "PNT",
    "defensive_identity.pressure": "PRS",
}


def format_value(metric: str, value: float | None) -> str:
    """Display text of a metric value: shares as percentages, rates with their own unit."""
    if value is None or pd.isna(value):
        return "-"
    if any(key in metric for key in ("ppp", "per_fga", "concentration")):
        return f"{value:.2f}"
    if abs(value) < 1:
        return f"{value * 100:.1f}%"
    return f"{value:.1f}"


def score_label(methodology: Methodology, score_id: str) -> tuple[str, list[str]]:
    """Readable name of a score id ``<dimension>.<score>`` and the labels of its metrics."""
    dim_name, score = score_id.split(".", 1)
    dim = methodology.dimensions[dim_name]
    labels = {name: m.label for name, m in methodology.metrics.items()}
    if dim.is_context:
        return labels[score], []
    if score == "performance":
        return f"{dim.label} performance", [labels[m] for m in dim.performance or {}]
    if dim.facets:
        facet = dim.facets[score]
        return facet.label, [labels[m] for m in facet.metrics]
    return f"{dim.label} style", [labels[m] for m in dim.style or {}]


def badge_description(methodology: Methodology, score_id: str, side: str, threshold: float) -> str:
    """E.g. "Pace & Transition style (pace, transition frequency) in the top 15% of the league."""
    name, metrics = score_label(methodology, score_id)
    share = round(100 - threshold) if side == "high" else round(threshold)
    detail = f" ({', '.join(m[0].lower() + m[1:] for m in metrics)})" if metrics else ""
    where = "top" if side == "high" else "bottom"
    return f"{name}{detail} in the {where} {share}% of the league."


def _with_confidence(con: duckdb.DuckDBPyConnection, frame: pd.DataFrame) -> pd.DataFrame:
    """Add each metric's confidence level (current season only; empty for complete seasons)."""
    levels = con.execute(
        "SELECT season, team_id, target AS metric, level AS confidence FROM marts.confidence"
    ).fetchdf()
    return frame.merge(levels, on=["season", "team_id", "metric"], how="left")


def _teams(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT d.season, d.team_id, d.team_abbreviation AS abbreviation, d.team_name AS name,
               a.gp, a.w, a.l, a.net_rating, a.snapshot_date,
               o.archetype AS offensive_archetype, o.provisional AS offensive_provisional,
               o.match AS offensive_match, o.runner_up AS offensive_runner_up,
               df.archetype AS defensive_archetype, df.provisional AS defensive_provisional,
               df.match AS defensive_match, df.runner_up AS defensive_runner_up,
               r.rating AS overall, r.rank AS overall_rank
        FROM staging.dim_team d
        JOIN staging.team_advanced a USING (season, team_id)
        LEFT JOIN marts.archetypes o
          ON o.season = d.season AND o.team_id = d.team_id AND o.family = 'offensive'
        LEFT JOIN marts.archetypes df
          ON df.season = d.season AND df.team_id = d.team_id AND df.family = 'defensive'
        LEFT JOIN marts.team_ratings r ON r.season = d.season AND r.team_id = d.team_id
        ORDER BY d.season, d.team_abbreviation
        """
    ).fetchdf()


def archetype_descriptions(methodology: Methodology) -> dict[str, str]:
    """Description of every archetype name; the fallback explains itself."""
    out = {}
    for family in methodology.archetypes.values():
        out.update({p.name: p.description for p in family.profiles})
        out[family.fallback] = "No marked style trait: every axis close to the league average."
    return out


def _cards(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    assert methodology.cards is not None
    order = {name: i for i, name in enumerate(methodology.cards.items)}
    cards = con.execute("SELECT * FROM marts.card_ratings").fetchdf()
    cards["position"] = cards["card"].map(order)
    cards["label"] = cards["card"].map(
        {name: c.label for name, c in methodology.cards.items.items()}
    )
    cards["dimension"] = cards["card"].map(
        {name: c.dimension for name, c in methodology.cards.items.items()}
    )
    cards["target"] = cards["card"].map(
        {name: c.target for name, c in methodology.cards.items.items()}
    )
    return cards.sort_values(["season", "team_id", "position"], ignore_index=True)


def _card_stats(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    stats = con.execute("SELECT * FROM marts.card_stats").fetchdf()
    assert methodology.cards is not None
    labels = {n: m.label for n, m in methodology.metrics.items()}
    custom = {
        (name, i): s.label
        for name, card in methodology.cards.items.items()
        for i, s in enumerate(card.stats)
        if s.label
    }
    stats["label"] = [
        custom.get((card, int(pos)), labels[metric])
        for card, pos, metric in zip(stats.card, stats.position, stats.metric, strict=True)
    ]
    stats["description"] = stats["metric"].map(
        {n: m.description for n, m in methodology.metrics.items()}
    )
    stats["value_text"] = [
        format_value(m, v) for m, v in zip(stats.metric, stats.value, strict=True)
    ]
    return _with_confidence(con, stats)


def _badges(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    assert methodology.cards is not None
    badges = con.execute("SELECT * FROM marts.badges").fetchdf()
    by_dimension = {c.dimension: name for name, c in methodology.cards.items.items()}
    badges["card"] = badges["score"].str.split(".").str[0].map(by_dimension)
    badges["family_label"] = badges["family"].map(
        {name: f.label for name, f in methodology.badges.items()}
    )
    badges["kind"] = badges["family"].map({name: f.kind for name, f in methodology.badges.items()})
    badges["description"] = [
        badge_description(methodology, s, side, t)
        for s, side, t in zip(badges.score, badges.side, badges.threshold, strict=True)
    ]
    return badges.sort_values(
        ["season", "team_id", "percentile"], ascending=[True, True, False], ignore_index=True
    )


def _style_dna(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    scores = con.execute(
        "SELECT season, team_id, dimension || '.' || score AS score, percentile "
        "FROM marts.scores WHERE kind = 'style'"
    ).fetchdf()
    scores = scores[scores["score"].isin(STYLE_CODES)].copy()
    scores["code"] = scores["score"].map(STYLE_CODES)
    scores["label"] = [score_label(methodology, s)[0] for s in scores["score"]]
    scores["position"] = scores["score"].map({s: i for i, s in enumerate(STYLE_CODES)})
    return scores.sort_values(["season", "team_id", "position"], ignore_index=True)


def _verdicts(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    """Performance metrics where the team ranks in the league top or bottom ``VERDICT_SIZE``."""
    values = con.execute(
        "SELECT season, team_id, metric, value, n_teams FROM marts.metric_values "
        "WHERE kind = 'performance' AND value IS NOT NULL"
    ).fetchdf()
    signs = {n: m.sign for n, m in methodology.metrics.items()}
    values["good"] = values["value"] * values["metric"].map(signs)
    values["rank"] = (
        values.groupby(["season", "metric"])["good"].rank(ascending=False, method="min")
    ).astype(int)
    values["side"] = None
    values.loc[values["rank"] <= VERDICT_SIZE, "side"] = "good"
    values.loc[values["rank"] > values["n_teams"] - VERDICT_SIZE, "side"] = "bad"
    out = values.dropna(subset=["side"]).copy()
    out["label"] = out["metric"].map({n: m.label for n, m in methodology.metrics.items()})
    out["value_text"] = [format_value(m, v) for m, v in zip(out.metric, out.value, strict=True)]
    columns = ["season", "team_id", "metric", "label", "value", "value_text", "rank", "n_teams"]
    out = _with_confidence(con, out[[*columns, "side"]])
    return out.sort_values(["season", "team_id", "side", "rank"], ignore_index=True)


def _rating_weights(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    weights = con.execute("SELECT * FROM marts.team_rating_weights").fetchdf()
    weights["label"] = weights["metric"].map({n: m.label for n, m in methodology.metrics.items()})
    return weights.sort_values(["season", "weight"], ascending=[True, False], ignore_index=True)


def export_app_data(
    con: duckdb.DuckDBPyConnection, methodology: Methodology, out_dir: Path
) -> dict[str, int]:
    """Write the app's tables as Parquet files in ``out_dir``; return their row counts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    teams = _teams(con)
    descriptions = archetype_descriptions(methodology)
    for side in ("offensive", "defensive"):
        teams[f"{side}_description"] = teams[f"{side}_archetype"].map(descriptions)
    tables = {
        "teams": teams,
        "cards": _cards(con, methodology),
        "card_stats": _card_stats(con, methodology),
        "badges": _badges(con, methodology),
        "style_dna": _style_dna(con, methodology),
        "verdicts": _verdicts(con, methodology),
        "rating_weights": _rating_weights(con, methodology),
    }
    for name, frame in tables.items():
        frame.to_parquet(out_dir / f"{name}.parquet", index=False)
    return {name: len(frame) for name, frame in tables.items()}

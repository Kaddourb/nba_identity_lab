"""Write the engine's results into the warehouse, schema ``marts``.

* ``marts.metric_values``: every metric of every team-season: raw value, z-score, percentile.
* ``marts.scores``: every style, facet, performance and context score, with its percentile.
* ``marts.score_components``: which metric enters which score, its weight and sign, and the
  evidence metrics. Joined with the two tables above, it answers "why this score?".
* ``marts.archetypes`` and ``marts.badges``: labels from the methodology's explicit rules, each
  with the percentiles and thresholds that triggered it.
* ``marts.card_ratings`` and ``marts.card_stats``: the team page's cards (decision #27), each
  rating traceable to its stats, their weights and z-scores.
* ``marts.team_ratings`` and ``marts.team_rating_weights``: the overall team rating (decision
  #29) and, for each season, the stat weights learned on the previous seasons' win%.
"""

from __future__ import annotations

import duckdb
import pandas as pd

from nba_identity_lab.engine.cards import card_ratings, card_stats
from nba_identity_lab.engine.confidence import mark_provisional, score_confidence
from nba_identity_lab.engine.extract import extract_metrics
from nba_identity_lab.engine.labels import assign_archetypes, assign_badges, percentiles
from nba_identity_lab.engine.scoring import components, score, standardize
from nba_identity_lab.engine.team_rating import team_ratings
from nba_identity_lab.methodology import Methodology

CONFIDENCE_COMMENT = (
    "Current season: reliability of each score after the team's games played, and its level."
)

MART_DESCRIPTIONS = {
    "metric_values": "Every methodology metric per team-season: value, z-score, percentile.",
    "scores": "Style, facet, performance and context scores per team-season, with percentiles.",
    "score_components": "Which metric enters which score (weight, sign), plus evidence metrics.",
    "archetypes": "Offensive and defensive archetype per team-season, with the rule and evidence.",
    "badges": "Style, strength/weakness and context badges per team-season, with percentiles.",
    "card_ratings": "Team-page card ratings per team-season (1-99), tier and rank in the season.",
    "card_stats": "Each card's stats per team-season: weight, direction, z-score, shown number.",
    "team_ratings": "Overall team rating per team-season (decision #29) and its rank.",
    "team_rating_weights": "Per season: stat weights learned on the previous seasons' win%.",
}


def write_frame(
    con: duckdb.DuckDBPyConnection, table: str, frame: pd.DataFrame, comment: str
) -> int:
    con.execute("CREATE SCHEMA IF NOT EXISTS marts")
    con.register("frame", frame)
    con.execute(f"CREATE OR REPLACE TABLE marts.{table} AS SELECT * FROM frame")
    con.unregister("frame")
    escaped = comment.replace("'", "''")  # COMMENT ON takes no parameters
    con.execute(f"COMMENT ON TABLE marts.{table} IS '{escaped}'")
    return len(frame)


def build_marts(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> dict[str, int]:
    values = standardize(extract_metrics(con, methodology))
    parts = components(methodology)
    scores = score(values, parts)
    kinds = {name: m.kind for name, m in methodology.metrics.items()}
    values["kind"] = values["metric"].map(kinds)

    wide = percentiles(scores, values)
    archetypes = assign_archetypes(wide, methodology)
    badges = assign_badges(wide, methodology)
    stats = card_stats(values, methodology)
    ratings = card_ratings(stats, methodology)
    columns = {c[0] for c in con.execute("DESCRIBE staging.team_advanced").fetchall()}
    wins = (
        con.execute("SELECT season, team_id, w_pct FROM staging.team_advanced").fetchdf()
        if "w_pct" in columns
        else pd.DataFrame(columns=["season", "team_id", "w_pct"])
    )
    overall, overall_weights = team_ratings(stats, wins, methodology)
    counts = {}
    for table, frame in (
        ("metric_values", values),
        ("scores", scores),
        ("score_components", parts),
        ("archetypes", archetypes),
        ("badges", badges),
        ("card_ratings", ratings),
        ("card_stats", stats),
        ("team_ratings", overall),
        ("team_rating_weights", overall_weights),
    ):
        counts[f"marts.{table}"] = write_frame(con, table, frame, MART_DESCRIPTIONS[table])
    return counts


def write_confidence(
    con: duckdb.DuckDBPyConnection,
    reliability: pd.DataFrame,
    methodology: Methodology,
    current_season: str,
) -> int:
    """Write ``marts.confidence`` and mark the current season's provisional labels."""
    games = con.execute("SELECT season, team_id, gp FROM staging.team_advanced").fetchdf()
    confidence = score_confidence(games, reliability, methodology, current_season)
    write_frame(con, "confidence", confidence, CONFIDENCE_COMMENT)
    archetypes = mark_provisional(
        con.execute("SELECT * FROM marts.archetypes").fetchdf(), confidence, "targets"
    )
    badges = mark_provisional(
        con.execute("SELECT * FROM marts.badges").fetchdf(), confidence, "score"
    )
    write_frame(con, "archetypes", archetypes, MART_DESCRIPTIONS["archetypes"])
    write_frame(con, "badges", badges, MART_DESCRIPTIONS["badges"])
    return len(confidence)

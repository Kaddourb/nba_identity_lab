"""Write the engine's results into the warehouse, schema ``marts``.

* ``marts.metric_values``: every metric of every team-season: raw value, z-score, percentile.
* ``marts.scores``: every style, facet, performance and context score, with its percentile.
* ``marts.score_components``: which metric enters which score, its weight and sign, and the
  evidence metrics. Joined with the two tables above, it answers "why this score?".
"""

from __future__ import annotations

import duckdb

from nba_identity_lab.engine.extract import extract_metrics
from nba_identity_lab.engine.scoring import components, score, standardize
from nba_identity_lab.methodology import Methodology

MART_DESCRIPTIONS = {
    "metric_values": "Every methodology metric per team-season: value, z-score, percentile.",
    "scores": "Style, facet, performance and context scores per team-season, with percentiles.",
    "score_components": "Which metric enters which score (weight, sign), plus evidence metrics.",
}


def build_marts(con: duckdb.DuckDBPyConnection, methodology: Methodology) -> dict[str, int]:
    values = standardize(extract_metrics(con, methodology))
    parts = components(methodology)
    scores = score(values, parts)
    kinds = {name: m.kind for name, m in methodology.metrics.items()}
    values["kind"] = values["metric"].map(kinds)

    con.execute("CREATE SCHEMA IF NOT EXISTS marts")
    counts = {}
    for table, frame in (
        ("metric_values", values),
        ("scores", scores),
        ("score_components", parts),
    ):
        con.register("frame", frame)
        con.execute(f"CREATE OR REPLACE TABLE marts.{table} AS SELECT * FROM frame")
        con.unregister("frame")
        con.execute(f"COMMENT ON TABLE marts.{table} IS '{MART_DESCRIPTIONS[table]}'")
        counts[f"marts.{table}"] = len(frame)
    return counts

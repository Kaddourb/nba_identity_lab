"""How reliable is a profile after N games? Reliability curves from past seasons.

For every metric and score, the reliability after N games is the correlation, over the completed
seasons since 2016-17, between the team's z-score (or score) after N games and at the end of the
season. Within-season z-scores make seasons comparable, so all team-seasons are pooled.

Three ways to get a team's value after N games:

* **observed**: from the stats NBA.com returns up to the cutoff date (``data/cutoffs/g<N>``);
* **proxy**: half-court metrics need Synergy transition data, which has no date filter: the
  cutoff value of the closest metric is used (offensive / defensive rating, r = 0.97);
* **simulated**: other Synergy metrics (play-type frequency and efficiency) are simulated: the
  end-of-season value plus the extra sampling noise of having played fewer possessions. A share
  ``p`` measured on ``n`` possessions has a noise variance ``p (1 - p) / n``; points per possession
  ``s^2 / n`` with ``s^2 = 1`` (points per possession range 0-3, standard deviation close to 1).
  Draws use a fixed seed, so results are reproducible.
"""

from __future__ import annotations

from collections.abc import Mapping

import duckdb
import numpy as np
import pandas as pd

from nba_identity_lab.engine.scoring import components, score
from nba_identity_lab.ingestion.cutoffs import FIRST_SEASON
from nba_identity_lab.methodology import Methodology

PROXIES = {
    "halfcourt_efficiency": "offensive_rating",
    "halfcourt_defensive_rating": "defensive_rating",
}
PPP_VARIANCE = 1.0
DRAWS = 200
SEED = 20261210
KEYS = ["season", "team_id", "metric"]

RELIABILITY_COMMENT = (
    "Reliability after N games: correlation between the value after N games and at season end."
)
NOISE_CHECK_COMMENT = "Three-point rate reliability: observed cutoffs vs the sampling-noise model."


def load_z(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Every metric z-score of the completed seasons (since 2016-17), from ``marts``."""
    return con.execute(
        "SELECT season, team_id, metric, z FROM marts.metric_values WHERE season >= ?",
        [FIRST_SEASON],
    ).fetchdf()


def games_played(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        "SELECT season, team_id, gp FROM staging.team_advanced WHERE season >= ?", [FIRST_SEASON]
    ).fetchdf()


def synergy_noise(final: duckdb.DuckDBPyConnection, methodology: Methodology) -> pd.DataFrame:
    """Per team-season and Synergy metric: raw noise variance per possession and possessions.

    Columns: season, team_id, metric, unit_variance (p(1-p) or s^2), n_final, sd_final.
    """
    rows = []
    plays = final.execute(
        """
        SELECT season, team_id, play_type, type_grouping, poss, poss_pct, ppp,
               poss / nullif(poss_pct, 0) AS team_plays
        FROM staging.play_types WHERE season >= ?
        """,
        [FIRST_SEASON],
    ).fetchdf()
    for name, metric in methodology.metrics.items():
        src = metric.source
        if src.table != "play_types":
            continue
        mask = pd.Series(True, index=plays.index)
        for column, expected in src.where.items():
            mask &= plays[column] == expected
        sel = plays[mask].copy()
        if src.column == "poss_pct":
            sel["unit_variance"] = sel["poss_pct"] * (1 - sel["poss_pct"])
            sel["n_final"] = sel["team_plays"]
            sel["value"] = sel["poss_pct"]
        elif src.column == "ppp":
            sel["unit_variance"] = PPP_VARIANCE
            sel["n_final"] = sel["poss"]
            sel["value"] = sel["ppp"]
        else:
            raise ValueError(f"No noise model for play-type column {src.column!r}")
        sel["metric"] = name
        sel["sd_final"] = sel.groupby("season")["value"].transform("std")
        rows.append(sel[["season", "team_id", "metric", "unit_variance", "n_final", "sd_final"]])
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def simulate(
    final_z: pd.DataFrame,
    noise: pd.DataFrame,
    gp: pd.DataFrame,
    games: int,
    rng: np.random.Generator,
    inflation: float = 1.0,
) -> pd.DataFrame:
    """One draw of Synergy z-scores after ``games`` games: final z plus extra sampling noise,
    multiplied by ``inflation`` (see ``noise_inflation``)."""
    sel = final_z.merge(noise, on=KEYS).merge(gp, on=["season", "team_id"])
    n_cut = sel["n_final"] * np.minimum(games / sel["gp"], 1.0)
    extra = inflation * sel["unit_variance"] * (1 / n_cut - 1 / sel["n_final"])
    sd_z = np.sqrt(extra.clip(lower=0)) / sel["sd_final"]
    sel["z"] = sel["z"] + rng.normal(0.0, 1.0, len(sel)) * sd_z
    return sel[[*KEYS, "z"]]


def cutoff_z(
    observed: pd.DataFrame, final_z: pd.DataFrame, simulated: pd.DataFrame
) -> pd.DataFrame:
    """Every metric's z after N games: observed, else proxy, else simulated."""
    out = observed.assign(method="observed")
    for metric, proxy in PROXIES.items():
        rows = observed[observed["metric"] == proxy].assign(metric=metric, method="proxy")
        out = pd.concat([out, rows], ignore_index=True)
    known = set(out["metric"])
    sim = simulated[~simulated["metric"].isin(known)].assign(method="simulated")
    out = pd.concat([out, sim], ignore_index=True)
    return out[out["metric"].isin(set(final_z["metric"]))]


def _corr(merged: pd.DataFrame, a: str, b: str) -> float:
    pair = merged[[a, b]].dropna()
    return float(pair[a].corr(pair[b])) if len(pair) > 2 else float("nan")


def reliability_curves(
    final: duckdb.DuckDBPyConnection,
    cutoffs: Mapping[int, duckdb.DuckDBPyConnection],
    methodology: Methodology,
    draws: int = DRAWS,
    inflation: Mapping[int, float] | None = None,
) -> pd.DataFrame:
    """Rows: kind (metric or score), dimension, name, games, r, method, games_actual."""
    final_z = load_z(final)
    gp = games_played(final)
    parts = components(methodology)
    final_scores = score(final_z, parts)
    noise = synergy_noise(final, methodology)
    rng = np.random.default_rng(SEED)
    rows = []
    for games, con in sorted(cutoffs.items()):
        observed = load_z(con)
        actual = float(games_played(con)["gp"].mean())
        draws_metric: dict[str, list[float]] = {}
        draws_score: dict[tuple[str, str], list[float]] = {}
        methods: dict[str, str] = {}
        n_draws = draws if not noise.empty else 1
        for _ in range(n_draws):
            factor = (inflation or {}).get(games, 1.0)
            sim = (
                simulate(final_z, noise, gp, games, rng, factor)
                if not noise.empty
                else final_z.iloc[0:0]
            )
            cut = cutoff_z(observed, final_z, sim)
            methods.update(dict(zip(cut["metric"], cut["method"], strict=False)))
            merged = final_z.merge(cut, on=KEYS, suffixes=("_final", "_cut"))
            for metric, grp in merged.groupby("metric"):
                draws_metric.setdefault(str(metric), []).append(_corr(grp, "z_final", "z_cut"))
            cut_scores = score(cut[[*KEYS, "z"]], parts)
            m = final_scores.merge(
                cut_scores, on=["season", "team_id", "dimension", "score"], suffixes=("_f", "_c")
            )
            for (dim, name), grp in m.groupby(["dimension", "score"]):
                draws_score.setdefault((str(dim), str(name)), []).append(
                    _corr(grp, "value_f", "value_c")
                )
        for metric, values in draws_metric.items():
            rows.append(
                ("metric", None, metric, games, np.nanmean(values), methods[metric], actual)
            )
        for (dim, name), values in draws_score.items():
            used = parts[(parts["dimension"] == dim) & (parts["score"] == name)]["metric"]
            method = "observed"
            if any(methods.get(m) == "simulated" for m in used):
                method = "partly simulated"
            elif any(methods.get(m) == "proxy" for m in used):
                method = "proxy"
            rows.append(("score", dim, name, games, np.nanmean(values), method, actual))
    return pd.DataFrame(
        rows, columns=["kind", "dimension", "name", "games", "r", "method", "games_actual"]
    )


def validate_noise_model(
    final: duckdb.DuckDBPyConnection, cutoffs: Mapping[int, duckdb.DuckDBPyConnection]
) -> pd.DataFrame:
    """Check the sampling-noise model where both methods are possible.

    The three-point rate is a share of field-goal attempts, like a play-type frequency is a share
    of possessions. Its reliability is measured on the observed cutoffs *and* simulated with the
    noise model from end-of-season values: the two should agree.
    """
    query = """
        SELECT d.season, d.team_id, d.three_point_rate AS value, b.fga, b.gp
        FROM staging.team_derived d JOIN staging.team_base b USING (season, team_id)
        WHERE d.season >= ?
    """
    final_df = final.execute(query, [FIRST_SEASON]).fetchdf()
    grouped = final_df.groupby("season")["value"]
    final_df["z"] = (final_df["value"] - grouped.transform("mean")) / grouped.transform("std")
    final_df["sd"] = grouped.transform("std")
    rng = np.random.default_rng(SEED)
    rows = []
    for games, con in sorted(cutoffs.items()):
        cut = con.execute(query, [FIRST_SEASON]).fetchdf()
        g = cut.groupby("season")["value"]
        cut["z_cut"] = (cut["value"] - g.transform("mean")) / g.transform("std")
        merged = final_df.merge(cut[["season", "team_id", "z_cut"]], on=["season", "team_id"])
        observed = float(merged["z"].corr(merged["z_cut"]))
        p = final_df["value"]
        n_final = final_df["fga"]
        n_cut = n_final * np.minimum(games / final_df["gp"], 1.0)
        sd_z = np.sqrt(p * (1 - p) * (1 / n_cut - 1 / n_final)) / final_df["sd"]
        sims = [
            float(final_df["z"].corr(final_df["z"] + rng.normal(0.0, 1.0, len(final_df)) * sd_z))
            for _ in range(DRAWS)
        ]
        rows.append(("three_point_rate", games, observed, float(np.mean(sims))))
    return pd.DataFrame(rows, columns=["metric", "games", "r_observed", "r_noise_model"])


def noise_inflation(validation: pd.DataFrame) -> dict[int, float]:
    """Per cutoff, how much more a share metric really moves than sampling noise alone predicts.

    With ``v`` the relative noise variance, ``r = 1 / sqrt(1 + v)``; the factor ``k`` makes the
    model match the observed three-point-rate reliability:
    ``k = (1/r_obs^2 - 1) / (1/r_model^2 - 1)``.
    It captures what sampling cannot: trades, injuries, a team changing its approach mid-season.
    It is never below 1.
    """
    factors = {}
    for row in validation.itertuples():
        observed = 1 / row.r_observed**2 - 1
        model = 1 / row.r_noise_model**2 - 1
        factors[int(row.games)] = max(1.0, observed / model) if model > 0 else 1.0
    return factors

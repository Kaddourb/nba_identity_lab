"""Reliability curves on hand-made warehouses: 30 teams, two seasons, two cutoffs."""

import duckdb
import numpy as np
import pandas as pd
import pytest

from nba_identity_lab.engine.reliability import reliability_curves
from nba_identity_lab.methodology import Methodology

SEASONS = ("2016-17", "2017-18")
TEAMS = range(1, 31)


def metric(table, column, kind="style", **source):
    return {
        "label": column,
        "description": column,
        "kind": kind,
        "sign": 1,
        "source": {"table": table, "column": column, **source},
    }


METHODOLOGY = Methodology.model_validate(
    {
        "version": 1,
        "normalization": {"scope": "season", "score": "zscore", "display": "percentile"},
        "metrics": {
            "pace": metric("team_advanced", "pace"),
            "noisy": metric("team_advanced", "net_rating", kind="performance"),
            "transition": metric("play_types", "poss_pct", where={"play_type": "transition"}),
        },
        "dimensions": {
            "tempo": {
                "label": "Tempo",
                "question": "?",
                "style": {"pace": 1, "transition": 1},
                "performance": {"noisy": 1},
            }
        },
    }
)


def make_db(z: pd.DataFrame, gp: int, play_types: pd.DataFrame | None) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("CREATE SCHEMA staging")
    con.execute("CREATE SCHEMA marts")
    con.register("z", z)
    con.execute("CREATE TABLE marts.metric_values AS SELECT * FROM z")
    teams = pd.DataFrame(
        [(s, t, gp) for s in SEASONS for t in TEAMS], columns=["season", "team_id", "gp"]
    )
    con.register("teams", teams)
    con.execute("CREATE TABLE staging.team_advanced AS SELECT * FROM teams")
    if play_types is not None:
        con.register("pt", play_types)
        con.execute("CREATE TABLE staging.play_types AS SELECT * FROM pt")
    return con


@pytest.fixture
def setup():
    rng = np.random.default_rng(0)
    final_rows, rows_10, rows_41 = [], [], []
    for season in SEASONS:
        pace = rng.normal(size=30)
        noisy = rng.normal(size=30)
        trans = rng.normal(size=30)
        for i, team in enumerate(TEAMS):
            final_rows += [
                (season, team, "pace", pace[i]),
                (season, team, "noisy", noisy[i]),
                (season, team, "transition", trans[i]),
            ]
            # pace is perfectly stable; the noisy metric is unrelated early, closer later
            rows_10 += [(season, team, "pace", pace[i]), (season, team, "noisy", rng.normal())]
            rows_41 += [
                (season, team, "pace", pace[i]),
                (season, team, "noisy", noisy[i] + 0.5 * rng.normal()),
            ]
    cols = ["season", "team_id", "metric", "z"]
    final_z = pd.DataFrame(final_rows, columns=cols)
    # Play types: 15% transition on 7,000 plays per team; values spread like a real league.
    pct = final_z[final_z.metric == "transition"].copy()
    pct["poss_pct"] = 0.15 + 0.02 * pct["z"]
    play_types = pd.DataFrame(
        {
            "season": pct["season"],
            "team_id": pct["team_id"],
            "play_type": "transition",
            "type_grouping": "offensive",
            "poss_pct": pct["poss_pct"],
            "poss": pct["poss_pct"] * 7000,
            "ppp": 1.1,
        }
    )
    final = make_db(final_z, 82, play_types)
    cutoffs = {
        10: make_db(pd.DataFrame(rows_10, columns=cols), 10, None),
        41: make_db(pd.DataFrame(rows_41, columns=cols), 41, None),
    }
    return final, cutoffs


def curve(curves: pd.DataFrame, kind: str, name: str) -> dict[int, float]:
    rows = curves[(curves.kind == kind) & (curves.name == name)]
    return dict(zip(rows.games, rows.r, strict=True))


def test_observed_metrics(setup) -> None:
    final, cutoffs = setup
    curves = reliability_curves(final, cutoffs, METHODOLOGY, draws=20)
    assert curve(curves, "metric", "pace") == pytest.approx({10: 1.0, 41: 1.0})
    noisy = curve(curves, "metric", "noisy")
    assert abs(noisy[10]) < 0.3 < 0.8 < noisy[41]  # unrelated early, reliable at mid-season


def test_simulated_synergy_metric_gains_reliability_with_games(setup) -> None:
    final, cutoffs = setup
    curves = reliability_curves(final, cutoffs, METHODOLOGY, draws=20)
    transition = curve(curves, "metric", "transition")
    assert 0.5 < transition[10] < transition[41] < 1.0
    method = curves[(curves.name == "transition")]["method"].unique().tolist()
    assert method == ["simulated"]


def test_scores_mixing_observed_and_simulated_metrics(setup) -> None:
    final, cutoffs = setup
    curves = reliability_curves(final, cutoffs, METHODOLOGY, draws=20)
    style = curves[(curves.kind == "score") & (curves.name == "style")]
    assert style["method"].unique().tolist() == ["partly simulated"]
    assert (style["r"] > 0.8).all()  # pace is perfectly stable, transition fairly stable
    assert curves["games_actual"].drop_duplicates().tolist() == [10.0, 41.0]

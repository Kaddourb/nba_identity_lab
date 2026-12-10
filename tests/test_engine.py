"""Engine tests on a tiny hand-made warehouse: three teams, two seasons."""

import duckdb
import pandas as pd
import pytest

from nba_identity_lab.engine.extract import extract_metrics
from nba_identity_lab.engine.marts import build_marts
from nba_identity_lab.engine.scoring import components, percentile, score, standardize
from nba_identity_lab.methodology import Methodology

SEASONS = ("2015-16", "2016-17")
TEAMS = (1, 2, 3)


def metric(table, column, kind="style", sign=1, **source):
    return {
        "label": column,
        "description": column,
        "kind": kind,
        "sign": sign,
        "source": {"table": table, "column": column, **source},
    }


METHODOLOGY = Methodology.model_validate(
    {
        "version": 1,
        "normalization": {"scope": "season", "score": "zscore", "display": "percentile"},
        "metrics": {
            "pace": metric("team_advanced", "pace"),
            "passes": metric("tracking_passing", "passes_made", per="100_possessions"),
            "screens": metric("team_hustle", "screen_assists", per="100_possessions"),
            "iso": metric("play_types", "poss_pct", where={"play_type": "isolation"}, sign=-1),
            "rating": metric("team_advanced", "off_rating", kind="performance"),
            "age": metric("team_structure", "minutes_weighted_age", kind="context"),
        },
        "dimensions": {
            "tempo": {
                "label": "Tempo",
                "question": "?",
                "facets": {
                    "speed": {"label": "Speed", "description": "", "metrics": {"pace": 1}},
                    "flow": {
                        "label": "Flow",
                        "description": "",
                        "metrics": {"passes": 1, "screens": 1},
                    },
                },
                "performance": {"rating": 1},
                "evidence": ["iso"],
            },
            "roster": {"label": "Roster", "question": "?", "indicators": ["age"]},
        },
    }
)


@pytest.fixture
def con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("CREATE SCHEMA staging")
    rows = []
    for s, season in enumerate(SEASONS):
        for t in TEAMS:
            rows.append(
                {
                    "season": season,
                    "team_id": t,
                    "gp": 10,
                    "min": 480.0,
                    "poss": 1000.0,
                    "pace": 95.0 + t + 5 * s,  # same ranks both seasons, different levels
                    "off_rating": 110.0 + t,
                    # tracking covered 8 of 10 games: 800 passes = 100 per 100 possessions
                    "passes_made": 800.0 * t,
                    "tracking_gp": 8,
                    "screen_assists": 50.0 * t,
                    "hustle_min": 480.0,
                    "poss_pct": 0.05 * t,
                    "age": 24.0 + t,
                }
            )
    df = pd.DataFrame(rows)
    con.register("df", df)
    con.execute(
        "CREATE TABLE staging.team_advanced AS "
        "SELECT season, team_id, gp, min, poss, pace, off_rating FROM df"
    )
    con.execute(
        "CREATE TABLE staging.tracking_passing AS "
        "SELECT season, team_id, tracking_gp AS gp, passes_made FROM df"
    )
    con.execute(
        "CREATE TABLE staging.team_hustle AS "
        "SELECT season, team_id, hustle_min AS min, screen_assists FROM df"
    )
    con.execute(
        "CREATE TABLE staging.play_types AS "
        "SELECT season, team_id, 'isolation' AS play_type, poss_pct FROM df "
        "UNION ALL SELECT season, team_id, 'transition', 0.5 FROM df"
    )
    con.execute(
        "CREATE TABLE staging.team_structure AS "
        "SELECT season, team_id, age AS minutes_weighted_age FROM df"
    )
    return con


def values_of(values: pd.DataFrame, metric: str, season: str = "2016-17") -> list[float]:
    rows = values[(values.metric == metric) & (values.season == season)].sort_values("team_id")
    return rows["value"].round(6).tolist()


def test_percentile_counts_teams_below() -> None:
    assert percentile(pd.Series([1.0, 2.0, 3.0])).tolist() == [0, 50, 100]
    assert percentile(pd.Series([1.0, 1.0, 3.0])).tolist() == [25, 25, 100]


def test_extraction_normalizes_and_filters(con) -> None:
    values = extract_metrics(con, METHODOLOGY)
    # passes: 800 x t over 8 tracked games of 10, 1000 possessions -> 100 x t per 100
    assert values_of(values, "passes") == [100, 200, 300]
    # hustle: prorated by minutes (480 / 480) -> 5 x t per 100
    assert values_of(values, "screens") == [5, 10, 15]
    # hustle is not reliable before 2016-17: no value at all in 2015-16
    assert values_of(values, "screens", "2015-16") == []
    # play types: only the requested play type
    assert values_of(values, "iso") == [0.05, 0.10, 0.15]


def test_scores_are_season_relative(con) -> None:
    values = standardize(extract_metrics(con, METHODOLOGY))
    pace = values[values.metric == "pace"].sort_values("team_id")
    # pace is 5 points higher in 2016-17, but the z-scores are identical: season-relative
    for season in SEASONS:
        assert pace[pace.season == season]["z"].tolist() == pytest.approx([-1, 0, 1])


def test_facets_weights_signs_and_missing_inputs(con) -> None:
    values = standardize(extract_metrics(con, METHODOLOGY))
    scores = score(values, components(METHODOLOGY))

    def get(season, name):
        rows = scores[(scores.season == season) & (scores.score == name)]
        return rows.sort_values("team_id")["value"].tolist()

    assert get("2016-17", "speed") == pytest.approx([-1, 0, 1])
    # flow = 1/2 passes z + 1/2 screens z
    assert get("2016-17", "flow") == pytest.approx([-1, 0, 1])
    # 2015-16 has no hustle: the flow score is left empty, not computed from passes alone
    assert all(pd.isna(get("2015-16", "flow")))
    assert get("2016-17", "performance") == pytest.approx([-1, 0, 1])
    assert get("2016-17", "age") == pytest.approx([-1, 0, 1])  # context indicator


def test_negative_sign_flips_the_metric(con) -> None:
    values = standardize(extract_metrics(con, METHODOLOGY))
    parts = pd.DataFrame(
        [("x", "iso_score", "style", "iso", "scored", 1.0, -1)],
        columns=components(METHODOLOGY).columns,
    )
    result = score(values, parts)
    team3 = result[(result.season == "2016-17") & (result.team_id == 3)]["value"].item()
    assert team3 == pytest.approx(-1)  # most isolations -> lowest on a "less isolation" score


def test_components_list_scored_and_evidence_metrics() -> None:
    parts = components(METHODOLOGY)
    flow = parts[parts.score == "flow"].set_index("metric")["weight"].to_dict()
    assert flow == {"passes": 0.5, "screens": 0.5}
    evidence = parts[parts.role == "evidence"]
    assert evidence["metric"].tolist() == ["iso"]


def test_build_marts_writes_explainable_tables(con) -> None:
    counts = build_marts(con, METHODOLOGY)
    assert counts["marts.metric_values"] == 6 * 3 * 2 - 3  # no hustle in 2015-16
    why = con.execute(
        """
        SELECT c.metric, c.weight, v.value
        FROM marts.score_components c
        JOIN marts.metric_values v USING (metric)
        WHERE c.score = 'flow' AND v.season = '2016-17' AND v.team_id = 3
        ORDER BY c.metric
        """
    ).fetchall()
    assert why == [("passes", 0.5, 300.0), ("screens", 0.5, 15.0)]

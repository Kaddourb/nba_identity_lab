"""Streamlit helpers shared by the app's pages: cached data, the season and team pickers (kept in
the URL so that a page can link to another), and the embedded HTML pages."""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from nba_identity_lab.app.data import load_tables
from nba_identity_lab.methodology import Methodology, load_methodology
from nba_identity_lab.settings import Paths, find_project_root


@st.cache_data
def tables() -> dict[str, pd.DataFrame]:
    return load_tables(Paths(find_project_root(Path(__file__).parent)).app_data_dir)


@st.cache_resource
def methodology() -> Methodology:
    return load_methodology(Paths(find_project_root(Path(__file__).parent)).methodology)


@st.cache_data
def template(name: str) -> str:
    return resources.files("nba_identity_lab.app").joinpath(name).read_text("utf-8")


def embed(name: str, payload: dict[str, Any]) -> None:
    """Render one of our HTML templates with its data. Every text is escaped in the page and the
    JSON cannot close the script tag: safe to embed with scripts."""
    data = json.dumps(payload).replace("</", "<\\/")
    st.iframe(template(name).replace("/*DATA*/", data), height="content")


def pick_season() -> str:
    """Season picker in the sidebar, shared by every page through the ``season`` URL parameter."""
    seasons = sorted(tables()["teams"]["season"].unique(), reverse=True)
    wanted = st.query_params.get("season")
    index = seasons.index(wanted) if wanted in seasons else 0
    season = st.sidebar.selectbox("Season", seasons, index=index)
    st.query_params["season"] = season
    return season


def pick_team(season: str, param: str = "team", label: str = "Team", rank: int = 1) -> int:
    """Team picker kept in the ``param`` URL parameter (an abbreviation). Default: the team
    ranked ``rank`` on the overall rating (1 = best), so two pickers start on different teams."""
    teams = tables()["teams"]
    in_season = teams[teams["season"] == season].sort_values("name").reset_index(drop=True)
    abbreviations = list(in_season["abbreviation"])
    wanted = st.query_params.get(param)
    if wanted in abbreviations:
        index = abbreviations.index(wanted)
    else:
        order = in_season.sort_values(["overall", "net_rating"], ascending=False).index
        index = int(order[min(rank, len(order)) - 1])
    names = dict(zip(in_season["abbreviation"], in_season["name"], strict=True))
    abbreviation = st.sidebar.selectbox(
        label, abbreviations, index=index, format_func=names.__getitem__
    )
    st.query_params[param] = abbreviation
    return int(in_season.loc[abbreviations.index(abbreviation), "team_id"])

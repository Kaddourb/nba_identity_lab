"""NBA Identity Lab: Streamlit entry point.

Run locally (after ``nba-identity-lab build`` or ``nba-identity-lab export``)::

    uv run streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path

import pandas as pd
import streamlit as st

from nba_identity_lab.app.data import load_tables, team_page
from nba_identity_lab.settings import Paths, find_project_root

st.set_page_config(page_title="NBA Identity Lab", layout="wide")
st.markdown(
    "<style>.block-container{padding-top:1.5rem;max-width:1320px}</style>", unsafe_allow_html=True
)


@st.cache_data
def tables() -> dict[str, pd.DataFrame]:
    return load_tables(Paths(find_project_root(Path(__file__).parent)).app_data_dir)


@st.cache_data
def template() -> str:
    return resources.files("nba_identity_lab.app").joinpath("team_page.html").read_text("utf-8")


data = tables()
teams = data["teams"]
seasons = sorted(teams["season"].unique(), reverse=True)

with st.sidebar:
    st.title("NBA Identity Lab")
    season = st.selectbox("Season", seasons)
    in_season = teams[teams["season"] == season].sort_values("name")
    default = int(in_season["net_rating"].values.argmax())
    name = st.selectbox("Team", list(in_season["name"]), index=default)
    st.caption(
        "Style is how a team plays, quality is how well. Ratings: 60 = league average. "
        "Statistics from NBA.com, regular season."
    )

team_id = int(in_season.loc[in_season["name"] == name, "team_id"].iloc[0])
page = team_page(data, season, team_id)
payload = json.dumps(page).replace("</", "<\\/")
# Our own template and data, every text escaped in the page: safe to embed with scripts.
st.iframe(template().replace("/*DATA*/", payload), height="content")

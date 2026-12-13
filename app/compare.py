"""Compare page: two teams of the same season, card by card and stat by stat."""

import streamlit as st

from nba_identity_lab.app.data import compare_page
from nba_identity_lab.app.ui import embed, pick_season, pick_team, tables

season = pick_season()
first = pick_team(season)
second = pick_team(season, param="vs", label="Opponent", rank=2)
if first == second:
    st.info("Pick two different teams to compare them.")
else:
    embed("compare_page.html", compare_page(tables(), season, first, second))

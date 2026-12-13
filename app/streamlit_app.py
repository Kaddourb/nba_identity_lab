"""NBA Identity Lab: Streamlit entry point and navigation.

Run locally (after ``nba-identity-lab build`` or ``nba-identity-lab export``)::

    uv run streamlit run app/streamlit_app.py

Sections: Teams now; Players will be added as a second section.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent

st.set_page_config(page_title="NBA Identity Lab", layout="wide")
st.markdown(
    "<style>.block-container{padding-top:3.5rem;max-width:1320px}</style>", unsafe_allow_html=True
)

navigation = st.navigation(
    {
        "Teams": [
            st.Page(HERE / "team.py", title="Team", url_path="team", default=True),
            st.Page(HERE / "league.py", title="League", url_path="league"),
            st.Page(HERE / "compare.py", title="Compare", url_path="compare"),
        ],
        "About": [
            st.Page(HERE / "methodology.py", title="Methodology", url_path="methodology"),
        ],
    },
    position="top",
)

with st.sidebar:
    st.title("NBA Identity Lab")
    st.caption(
        "Style is how a team plays, quality is how well. Ratings: 60 = league average. "
        "Statistics from NBA.com, regular season. Players: coming later."
    )

navigation.run()

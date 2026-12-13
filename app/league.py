"""League page: every team of the season ranked, and the archetype landscape."""

from nba_identity_lab.app.data import league_page
from nba_identity_lab.app.ui import embed, pick_season, tables

season = pick_season()
embed("league_page.html", league_page(tables(), season))

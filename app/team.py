"""Team page: one team-season's cards, radar, badges and verdicts."""

from nba_identity_lab.app.data import team_page
from nba_identity_lab.app.ui import embed, pick_season, pick_team, tables

season = pick_season()
team_id = pick_team(season)
embed("team_page.html", team_page(tables(), season, team_id))

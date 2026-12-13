"""Methodology page: how every number is computed, read from the configuration."""

from nba_identity_lab.app.data import methodology_page
from nba_identity_lab.app.ui import embed, methodology, pick_season, tables

season = pick_season()
embed("methodology_page.html", methodology_page(methodology(), tables(), season))

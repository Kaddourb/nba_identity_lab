"""Catalog of every dataset fetched from stats.nba.com.

Each dataset becomes one table in the warehouse (``raw.<name>`` then ``staging.<name>``).
All requests ask for season **totals**: units (per 100 possessions...) are applied later by the
engine, so the warehouse stays reversible (decision #10).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from nba_api.stats.endpoints import (
    leaguedashplayerstats,
    leaguedashptstats,
    leaguedashteamshotlocations,
    leaguedashteamstats,
    leaguegamelog,
    leaguehustlestatsteam,
    synergyplaytypes,
)

Grain = Literal["team", "team_play_type", "player", "player_team", "team_game"]

GRAIN_KEYS: dict[Grain, tuple[str, ...]] = {
    "team": ("season", "team_id"),
    "team_play_type": ("season", "team_id", "play_type", "type_grouping"),
    "player": ("season", "player_id"),
    "player_team": ("season", "team_id", "player_id"),
    "team_game": ("season", "game_id", "team_id"),
}

# The 30 franchises' ids are stable and consecutive (Atlanta 1610612737 ... Washington 1610612766).
TEAM_IDS = tuple(str(team_id) for team_id in range(1610612737, 1610612767))


@dataclass(frozen=True)
class DatasetSpec:
    """One dataset: an nba_api endpoint, fixed parameters and optional variants.

    A variant is an extra set of parameters fetched separately and stored in the same table
    (e.g. one request per play type). Each (season, variant) is one HTTP request.
    """

    name: str
    description: str
    grain: Grain
    endpoint: Any
    params: Mapping[str, str]
    variants: tuple[Mapping[str, str], ...] = field(default=({},))
    # Request parameter whose value is the row's team (see player_team_base). None: use TEAM_ID.
    team_from_variant: str | None = None
    # First season whose data is reliable; earlier seasons are stored but never scored.
    first_reliable_season: str | None = None

    @property
    def keys(self) -> tuple[str, ...]:
        return GRAIN_KEYS[self.grain]


def variant_key(variant: Mapping[str, str]) -> str:
    """Stable folder name for a variant, e.g. ``isolation__offensive``; ``all`` when empty."""
    return "__".join(value.lower() for value in variant.values()) or "all"


def _team_dash(name: str, measure: str, description: str) -> DatasetSpec:
    return DatasetSpec(
        name=name,
        description=description,
        grain="team",
        endpoint=leaguedashteamstats.LeagueDashTeamStats,
        params={"measure_type_detailed_defense": measure, "per_mode_detailed": "Totals"},
    )


def _tracking(name: str, measure: str, description: str) -> DatasetSpec:
    return DatasetSpec(
        name=name,
        description=description,
        grain="team",
        endpoint=leaguedashptstats.LeagueDashPtStats,
        params={"player_or_team": "Team", "pt_measure_type": measure, "per_mode_simple": "Totals"},
    )


PLAY_TYPES = (
    "Isolation",
    "Transition",
    "PRBallHandler",
    "PRRollman",
    "Postup",
    "Spotup",
    "Handoff",
    "Cut",
    "OffScreen",
    "OffRebound",
    "Misc",
)

CATALOG: tuple[DatasetSpec, ...] = (
    # --- Box score families (LeagueDashTeamStats) ---
    _team_dash("team_base", "Base", "Traditional box score totals per team."),
    _team_dash(
        "team_advanced",
        "Advanced",
        "Advanced team ratings: offensive/defensive/net rating, pace, possessions, AST%, REB%.",
    ),
    _team_dash(
        "team_four_factors",
        "Four Factors",
        "Dean Oliver's four factors (eFG%, TOV%, OREB%, FT rate), own and opponent.",
    ),
    _team_dash(
        "team_misc",
        "Misc",
        "Points in the paint, fast-break, second-chance and off-turnover points, own and opponent.",
    ),
    _team_dash(
        "team_scoring",
        "Scoring",
        "How points are scored: share by shot type and share of assisted/unassisted makes.",
    ),
    _team_dash("team_opponent", "Opponent", "Box score totals allowed to opponents."),
    _team_dash(
        "team_defense", "Defense", "Defensive summary: defensive rating, opponent points by type."
    ),
    # --- Shot zones ---
    DatasetSpec(
        name="team_shot_zones",
        description="Shot attempts and makes by court zone (restricted area, paint, mid-range...).",
        grain="team",
        endpoint=leaguedashteamshotlocations.LeagueDashTeamShotLocations,
        params={
            "distance_range": "By Zone",
            "measure_type_simple": "Base",
            "per_mode_detailed": "Totals",
        },
    ),
    DatasetSpec(
        name="team_shot_zones_opponent",
        description="Opponent shot attempts and makes by court zone.",
        grain="team",
        endpoint=leaguedashteamshotlocations.LeagueDashTeamShotLocations,
        params={
            "distance_range": "By Zone",
            "measure_type_simple": "Opponent",
            "per_mode_detailed": "Totals",
        },
    ),
    # --- Player tracking (available since 2013-14) ---
    _tracking(
        "tracking_passing", "Passing", "Passes made/received, potential and secondary assists."
    ),
    _tracking(
        "tracking_possessions", "Possessions", "Touches, time of possession, seconds per touch."
    ),
    _tracking("tracking_drives", "Drives", "Drives to the basket and what they produce."),
    _tracking("tracking_catch_shoot", "CatchShoot", "Catch-and-shoot attempts and efficiency."),
    _tracking("tracking_pull_up", "PullUpShot", "Pull-up attempts and efficiency."),
    _tracking("tracking_speed_distance", "SpeedDistance", "Distance run and average speed."),
    _tracking("tracking_rebounding", "Rebounding", "Rebound chances, contested rebounds."),
    _tracking("tracking_paint_touch", "PaintTouch", "Touches in the paint and their outcomes."),
    _tracking("tracking_post_touch", "PostTouch", "Post-up touches and their outcomes."),
    _tracking("tracking_defense", "Defense", "Rim protection and defended shots."),
    # --- Play types (Synergy, available since 2015-16) ---
    DatasetSpec(
        name="play_types",
        description=(
            "Synergy play types (isolation, pick-and-roll, transition...): frequency and points "
            "per possession, offensive and defensive. One row per team, play type and side."
        ),
        grain="team_play_type",
        endpoint=synergyplaytypes.SynergyPlayTypes,
        params={"player_or_team_abbreviation": "T", "per_mode_simple": "Totals"},
        variants=tuple(
            {"play_type_nullable": play_type, "type_grouping_nullable": side}
            for play_type in PLAY_TYPES
            for side in ("offensive", "defensive")
        ),
    ),
    # --- Hustle ---
    DatasetSpec(
        name="team_hustle",
        description="Hustle stats: contested shots, deflections, screen assists, box-outs.",
        grain="team",
        endpoint=leaguehustlestatsteam.LeagueHustleStatsTeam,
        params={"per_mode_time": "Totals"},
        # 2015-16 covers 15 teams with a few minutes each (phase 1 checks).
        first_reliable_season="2016-17",
    ),
    # --- Players (for Team Structure: how production is shared) ---
    DatasetSpec(
        name="player_base",
        description="Traditional box score totals per player (team = last team of the season).",
        grain="player",
        endpoint=leaguedashplayerstats.LeagueDashPlayerStats,
        params={"measure_type_detailed_defense": "Base", "per_mode_detailed": "Totals"},
    ),
    DatasetSpec(
        name="player_advanced",
        description="Advanced player stats, including usage rate and possessions.",
        grain="player",
        endpoint=leaguedashplayerstats.LeagueDashPlayerStats,
        params={"measure_type_detailed_defense": "Advanced", "per_mode_detailed": "Totals"},
    ),
    DatasetSpec(
        name="player_team_base",
        description=(
            "Box score totals per player **and team**: a player traded mid-season has one row per "
            "team he played for (player_base credits his whole season to his last team)."
        ),
        grain="player_team",
        endpoint=leaguedashplayerstats.LeagueDashPlayerStats,
        params={"measure_type_detailed_defense": "Base", "per_mode_detailed": "Totals"},
        variants=tuple({"team_id_nullable": team_id} for team_id in TEAM_IDS),
        # NBA.com fills TEAM_ID with the player's *current* team even when the stats are filtered
        # on another team: the team requested is the one the row belongs to.
        team_from_variant="team_id_nullable",
    ),
    # --- Games ---
    DatasetSpec(
        name="team_game_log",
        description="One row per team and game: box score of every regular-season game.",
        grain="team_game",
        endpoint=leaguegamelog.LeagueGameLog,
        params={"player_or_team_abbreviation": "T"},
    ),
)

CATALOG_BY_NAME: dict[str, DatasetSpec] = {spec.name: spec for spec in CATALOG}

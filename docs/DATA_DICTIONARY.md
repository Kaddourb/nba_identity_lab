# Data dictionary

Generated automatically on 2026-12-11 by `nba-identity-lab dictionary`. Do not edit by hand.

Source: stats.nba.com via `nba_api`, regular season, season **totals** (units such as per 100 possessions are applied later by the engine).
Every table also has `season`, `season_type` and `snapshot_date` (the day the data was downloaded).

## Tables

| Table | Grain (one row per) | Seasons | Rows | Description |
|---|---|---|---|---|
| [`dim_team`](#dim_team) | season, team_id | 2015-16 → 2026-27 (12) | 360 | One row per team and season: id, abbreviation and name. |
| [`play_types`](#play_types) | season, team_id, play_type, type_grouping | 2015-16 → 2026-27 (12) | 7920 | Synergy play types (isolation, pick-and-roll, transition...): frequency and points per possession, offensive and defensive. One row per team, play type and side. |
| [`player_advanced`](#player_advanced) | season, player_id | 2015-16 → 2026-27 (12) | 6460 | Advanced player stats, including usage rate and possessions. |
| [`player_base`](#player_base) | season, player_id | 2015-16 → 2026-27 (12) | 6460 | Traditional box score totals per player (team = last team of the season). |
| [`player_team_base`](#player_team_base) | season, team_id, player_id | 2015-16 → 2026-27 (12) | 7306 | Box score totals per player **and team**: a player traded mid-season has one row per team he played for (player_base credits his whole season to his last team). |
| [`team_advanced`](#team_advanced) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Advanced team ratings: offensive/defensive/net rating, pace, possessions, AST%, REB%. |
| [`team_base`](#team_base) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Traditional box score totals per team. |
| [`team_defense`](#team_defense) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Defensive summary: defensive rating, opponent points by type. |
| [`team_derived`](#team_derived) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Team metrics computed from several tables (formulas in warehouse/derived.py). |
| [`team_four_factors`](#team_four_factors) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Dean Oliver's four factors (eFG%, TOV%, OREB%, FT rate), own and opponent. |
| [`team_game_log`](#team_game_log) | season, game_id, team_id | 2015-16 → 2026-27 (12) | 27102 | One row per team and game: box score of every regular-season game. |
| [`team_hustle`](#team_hustle) | season, team_id | 2015-16 → 2026-27 (12) | 345 | Hustle stats: contested shots, deflections, screen assists, box-outs. |
| [`team_misc`](#team_misc) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Points in the paint, fast-break, second-chance and off-turnover points, own and opponent. |
| [`team_opponent`](#team_opponent) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Box score totals allowed to opponents. |
| [`team_scoring`](#team_scoring) | season, team_id | 2015-16 → 2026-27 (12) | 360 | How points are scored: share by shot type and share of assisted/unassisted makes. |
| [`team_shot_zones`](#team_shot_zones) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Shot attempts and makes by court zone (restricted area, paint, mid-range...). |
| [`team_shot_zones_opponent`](#team_shot_zones_opponent) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Opponent shot attempts and makes by court zone. |
| [`team_structure`](#team_structure) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Roster structure per team and season, from per-team player stats (formulas in warehouse/derived.py). Context, not playing style (decision #19). |
| [`tracking_catch_shoot`](#tracking_catch_shoot) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Catch-and-shoot attempts and efficiency. |
| [`tracking_defense`](#tracking_defense) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Rim protection and defended shots. |
| [`tracking_drives`](#tracking_drives) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Drives to the basket and what they produce. |
| [`tracking_paint_touch`](#tracking_paint_touch) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Touches in the paint and their outcomes. |
| [`tracking_passing`](#tracking_passing) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Passes made/received, potential and secondary assists. |
| [`tracking_possessions`](#tracking_possessions) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Touches, time of possession, seconds per touch. |
| [`tracking_post_touch`](#tracking_post_touch) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Post-up touches and their outcomes. |
| [`tracking_pull_up`](#tracking_pull_up) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Pull-up attempts and efficiency. |
| [`tracking_rebounding`](#tracking_rebounding) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Rebound chances, contested rebounds. |
| [`tracking_speed_distance`](#tracking_speed_distance) | season, team_id | 2015-16 → 2026-27 (12) | 360 | Distance run and average speed. |

## dim_team

One row per team and season: id, abbreviation and name.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |

## play_types

Synergy play types (isolation, pick-and-roll, transition...): frequency and points per possession, offensive and defensive. One row per team, play type and side.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `season_id` | VARCHAR | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `play_type` | VARCHAR | 100% |  |  |
| `type_grouping` | VARCHAR | 100% |  |  |
| `percentile` | DOUBLE | 100% | 0 | 1 |
| `gp` | BIGINT | 100% | 21 | 82 |
| `poss_pct` | DOUBLE | 100% | 0.004 | 0.343 |
| `ppp` | DOUBLE | 100% | 0.273 | 1.507 |
| `fg_pct` | DOUBLE | 100% | 0.179 | 0.763 |
| `ft_poss_pct` | DOUBLE | 100% | 0.014 | 0.413 |
| `tov_poss_pct` | DOUBLE | 100% | 0.019 | 0.702 |
| `sf_poss_pct` | DOUBLE | 100% | 0 | 0.254 |
| `plusone_poss_pct` | DOUBLE | 100% | 0 | 0.152 |
| `score_poss_pct` | DOUBLE | 100% | 0.143 | 0.771 |
| `efg_pct` | DOUBLE | 100% | 0.196 | 0.763 |
| `poss` | BIGINT | 100% | 18 | 3146 |
| `pts` | BIGINT | 100% | 20 | 3318 |
| `fgm` | BIGINT | 100% | 5 | 1126 |
| `fga` | BIGINT | 100% | 14 | 2732 |
| `fgmx` | BIGINT | 100% | 6 | 1606 |

## player_advanced

Advanced player stats, including usage rate and possessions.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `player_id` | BIGINT | 100% | 708 | 1643813 |
| `player_name` | VARCHAR | 100% |  |  |
| `nickname` | VARCHAR | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `age` | DOUBLE | 100% | 19 | 43 |
| `gp` | BIGINT | 100% | 1 | 84 |
| `w` | BIGINT | 100% | 0 | 73 |
| `l` | BIGINT | 100% | 0 | 71 |
| `w_pct` | DOUBLE | 100% | 0 | 1 |
| `min` | DOUBLE | 100% | 0.4 | 43.5 |
| `e_off_rating` | DOUBLE | 100% | 0 | 300 |
| `off_rating` | DOUBLE | 100% | 0 | 250 |
| `sp_work_off_rating` | DOUBLE | 100% | 0 | 250 |
| `e_def_rating` | DOUBLE | 100% | 0 | 300 |
| `def_rating` | DOUBLE | 100% | 0 | 250 |
| `sp_work_def_rating` | DOUBLE | 100% | 0 | 250 |
| `e_net_rating` | DOUBLE | 100% | -300 | 300 |
| `net_rating` | DOUBLE | 100% | -250 | 250 |
| `sp_work_net_rating` | DOUBLE | 100% | -250 | 250 |
| `ast_pct` | DOUBLE | 100% | 0 | 1 |
| `ast_to` | DOUBLE | 100% | 0 | 13 |
| `ast_ratio` | DOUBLE | 100% | 0 | 100 |
| `oreb_pct` | DOUBLE | 100% | 0 | 0.5 |
| `dreb_pct` | DOUBLE | 100% | 0 | 1 |
| `reb_pct` | DOUBLE | 100% | 0 | 0.5 |
| `tm_tov_pct` | DOUBLE | 100% | 0 | 100 |
| `e_tov_pct` | DOUBLE | 100% | 0 | 100 |
| `efg_pct` | DOUBLE | 100% | 0 | 1.5 |
| `ts_pct` | DOUBLE | 100% | 0 | 1.5 |
| `usg_pct` | DOUBLE | 100% | 0 | 0.571 |
| `e_usg_pct` | DOUBLE | 100% | 0 | 0.612 |
| `e_pace` | DOUBLE | 100% | 52.65 | 133.8 |
| `pace` | DOUBLE | 100% | 70.43 | 150.8 |
| `pace_per40` | DOUBLE | 100% | 58.7 | 125.7 |
| `sp_work_pace` | DOUBLE | 100% | 70.43 | 150.8 |
| `pie` | DOUBLE | 100% | -4 | 1 |
| `poss` | BIGINT | 100% | 1 | 6486 |
| `fgm` | BIGINT | 100% | 0 | 860 |
| `fga` | BIGINT | 100% | 0 | 1941 |
| `fgm_pg` | DOUBLE | 100% | 0 | 12.5 |
| `fga_pg` | DOUBLE | 100% | 0 | 26 |
| `fg_pct` | DOUBLE | 100% | 0 | 1 |
| `team_count` | BIGINT | 100% | 1 | 4 |

## player_base

Traditional box score totals per player (team = last team of the season).

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `player_id` | BIGINT | 100% | 708 | 1643813 |
| `player_name` | VARCHAR | 100% |  |  |
| `nickname` | VARCHAR | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `age` | DOUBLE | 100% | 19 | 43 |
| `gp` | BIGINT | 100% | 1 | 84 |
| `w` | BIGINT | 100% | 0 | 73 |
| `l` | BIGINT | 100% | 0 | 71 |
| `w_pct` | DOUBLE | 100% | 0 | 1 |
| `min` | DOUBLE | 100% | 0.5167 | 3125 |
| `fgm` | BIGINT | 100% | 0 | 860 |
| `fga` | BIGINT | 100% | 0 | 1941 |
| `fg_pct` | DOUBLE | 100% | 0 | 1 |
| `fg3m` | BIGINT | 100% | 0 | 402 |
| `fg3a` | BIGINT | 100% | 0 | 1028 |
| `fg3_pct` | DOUBLE | 100% | 0 | 1 |
| `ftm` | BIGINT | 100% | 0 | 754 |
| `fta` | BIGINT | 100% | 0 | 881 |
| `ft_pct` | DOUBLE | 100% | 0 | 1 |
| `oreb` | BIGINT | 100% | 0 | 423 |
| `dreb` | BIGINT | 100% | 0 | 848 |
| `reb` | BIGINT | 100% | 0 | 1247 |
| `ast` | BIGINT | 100% | 0 | 907 |
| `tov` | BIGINT | 100% | 0 | 464 |
| `stl` | BIGINT | 100% | 0 | 229 |
| `blk` | BIGINT | 100% | 0 | 269 |
| `blka` | BIGINT | 100% | 0 | 131 |
| `pf` | BIGINT | 100% | 0 | 292 |
| `pfd` | BIGINT | 100% | 0 | 604 |
| `pts` | BIGINT | 100% | 0 | 2818 |
| `plus_minus` | BIGINT | 100% | -798 | 1072 |
| `nba_fantasy_pts` | DOUBLE | 100% | -2.3 | 4906 |
| `dd2` | BIGINT | 100% | 0 | 77 |
| `td3` | BIGINT | 100% | 0 | 42 |
| `wnba_fantasy_pts` | DOUBLE | 100% | 0 | 4788 |
| `fp_high_score` | DOUBLE | 91% | 0 | 5591 |
| `team_count` | BIGINT | 100% | 1 | 4 |

## player_team_base

Box score totals per player **and team**: a player traded mid-season has one row per team he played for (player_base credits his whole season to his last team).

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `player_id` | BIGINT | 100% | 708 | 1643813 |
| `player_name` | VARCHAR | 100% |  |  |
| `nickname` | VARCHAR | 100% |  |  |
| `player_current_team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `player_current_team_abbreviation` | VARCHAR | 100% |  |  |
| `age` | DOUBLE | 100% | 19 | 43 |
| `gp` | BIGINT | 100% | 1 | 82 |
| `w` | BIGINT | 100% | 0 | 73 |
| `l` | BIGINT | 100% | 0 | 71 |
| `w_pct` | DOUBLE | 100% | 0 | 1 |
| `min` | DOUBLE | 100% | 0.5167 | 3125 |
| `fgm` | BIGINT | 100% | 0 | 860 |
| `fga` | BIGINT | 100% | 0 | 1941 |
| `fg_pct` | DOUBLE | 100% | 0 | 1 |
| `fg3m` | BIGINT | 100% | 0 | 402 |
| `fg3a` | BIGINT | 100% | 0 | 1028 |
| `fg3_pct` | DOUBLE | 100% | 0 | 1 |
| `ftm` | BIGINT | 100% | 0 | 754 |
| `fta` | BIGINT | 100% | 0 | 881 |
| `ft_pct` | DOUBLE | 100% | 0 | 1 |
| `oreb` | BIGINT | 100% | 0 | 423 |
| `dreb` | BIGINT | 100% | 0 | 848 |
| `reb` | BIGINT | 100% | 0 | 1247 |
| `ast` | BIGINT | 100% | 0 | 907 |
| `tov` | BIGINT | 100% | 0 | 464 |
| `stl` | BIGINT | 100% | 0 | 229 |
| `blk` | BIGINT | 100% | 0 | 269 |
| `blka` | BIGINT | 100% | 0 | 131 |
| `pf` | BIGINT | 100% | 0 | 292 |
| `pfd` | BIGINT | 100% | 0 | 604 |
| `pts` | BIGINT | 100% | 0 | 2818 |
| `plus_minus` | BIGINT | 100% | -798 | 1072 |
| `nba_fantasy_pts` | DOUBLE | 100% | -2.3 | 4906 |
| `dd2` | BIGINT | 100% | 0 | 77 |
| `td3` | BIGINT | 100% | 0 | 42 |
| `wnba_fantasy_pts` | DOUBLE | 100% | 0 | 4788 |
| `fp_high_score` | DOUBLE | 100% | 0 | 5591 |
| `team_count` | BIGINT | 100% | 1 | 1 |

## team_advanced

Advanced team ratings: offensive/defensive/net rating, pace, possessions, AST%, REB%.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `e_off_rating` | DOUBLE | 100% | 96.6 | 120.2 |
| `off_rating` | DOUBLE | 100% | 98.4 | 122.2 |
| `e_def_rating` | DOUBLE | 100% | 96.6 | 119.6 |
| `def_rating` | DOUBLE | 100% | 98.2 | 121.5 |
| `e_net_rating` | DOUBLE | 100% | -13.4 | 12.6 |
| `net_rating` | DOUBLE | 100% | -12.7 | 12.7 |
| `ast_pct` | DOUBLE | 100% | 0.472 | 0.714 |
| `ast_to` | DOUBLE | 100% | 1.21 | 2.38 |
| `ast_ratio` | DOUBLE | 100% | 14.1 | 21.2 |
| `oreb_pct` | DOUBLE | 100% | 0.216 | 0.388 |
| `dreb_pct` | DOUBLE | 100% | 0.637 | 0.775 |
| `reb_pct` | DOUBLE | 100% | 0.459 | 0.545 |
| `tm_tov_pct` | DOUBLE | 100% | 0.112 | 0.182 |
| `efg_pct` | DOUBLE | 100% | 0.46 | 0.578 |
| `ts_pct` | DOUBLE | 100% | 0.509 | 0.616 |
| `e_pace` | DOUBLE | 100% | 93.3 | 107.2 |
| `pace` | DOUBLE | 100% | 91.66 | 105.5 |
| `pace_per40` | DOUBLE | 100% | 76.39 | 87.93 |
| `poss` | BIGINT | 100% | 2013 | 8642 |
| `pie` | DOUBLE | 100% | 0.424 | 0.579 |

## team_base

Traditional box score totals per team.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `fgm` | BIGINT | 100% | 754 | 3855 |
| `fga` | BIGINT | 100% | 1779 | 7739 |
| `fg_pct` | DOUBLE | 100% | 0.41 | 0.507 |
| `fg3m` | BIGINT | 100% | 227 | 1457 |
| `fg3a` | BIGINT | 100% | 662 | 3955 |
| `fg3_pct` | DOUBLE | 100% | 0.317 | 0.416 |
| `ftm` | BIGINT | 100% | 351 | 1853 |
| `fta` | BIGINT | 100% | 431 | 2407 |
| `ft_pct` | DOUBLE | 100% | 0.668 | 0.839 |
| `oreb` | BIGINT | 100% | 210 | 1233 |
| `dreb` | BIGINT | 100% | 602 | 3316 |
| `reb` | BIGINT | 100% | 880 | 4078 |
| `ast` | BIGINT | 100% | 466 | 2542 |
| `tov` | DOUBLE | 100% | 287 | 1417 |
| `stl` | BIGINT | 100% | 149 | 856 |
| `blk` | BIGINT | 100% | 76 | 612 |
| `blka` | BIGINT | 100% | 88 | 535 |
| `pf` | BIGINT | 100% | 407 | 2030 |
| `pfd` | BIGINT | 100% | 433 | 1969 |
| `pts` | BIGINT | 100% | 2156 | 10110 |
| `plus_minus` | DOUBLE | 100% | -1020 | 1055 |

## team_defense

Defensive summary: defensive rating, opponent points by type.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `def_rating` | DOUBLE | 100% | 98.2 | 121.5 |
| `dreb` | BIGINT | 100% | 602 | 3316 |
| `dreb_pct` | DOUBLE | 100% | 0.637 | 0.775 |
| `stl` | BIGINT | 100% | 149 | 856 |
| `blk` | BIGINT | 100% | 76 | 612 |
| `opp_pts_off_tov` | DOUBLE | 100% | 329 | 1790 |
| `opp_pts_2nd_chance` | DOUBLE | 100% | 229 | 1485 |
| `opp_pts_fb` | DOUBLE | 100% | 242 | 1594 |
| `opp_pts_paint` | DOUBLE | 100% | 852 | 4792 |

## team_derived

Team metrics computed from several tables (formulas in warehouse/derived.py).

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `three_point_rate` | DOUBLE | 100% | 0.1895 | 0.5358 |
| `rim_rate` | DOUBLE | 100% | 0.187 | 0.4012 |
| `midrange_rate` | DOUBLE | 100% | 0.0449 | 0.3307 |
| `pull_up_share` | DOUBLE | 100% | 0.134 | 0.3789 |
| `halfcourt_efficiency` | DOUBLE | 100% | 97.02 | 123.1 |
| `opp_three_point_rate` | DOUBLE | 100% | 0.2432 | 0.4852 |
| `opp_rim_rate` | DOUBLE | 100% | 0.191 | 0.3796 |
| `opp_midrange_rate` | DOUBLE | 100% | 0.0664 | 0.2804 |
| `halfcourt_defensive_rating` | DOUBLE | 100% | 97.07 | 122.1 |
| `two_point_pct` | DOUBLE | 100% | 0.4536 | 0.5954 |
| `free_throw_points_per_fga` | DOUBLE | 100% | 0.1427 | 0.2799 |
| `opp_two_point_pct` | DOUBLE | 100% | 0.4568 | 0.5935 |
| `opp_free_throw_points_per_fga` | DOUBLE | 100% | 0.1453 | 0.2847 |

## team_four_factors

Dean Oliver's four factors (eFG%, TOV%, OREB%, FT rate), own and opponent.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `efg_pct` | DOUBLE | 100% | 0.46 | 0.578 |
| `fta_rate` | DOUBLE | 100% | 0.194 | 0.352 |
| `tm_tov_pct` | DOUBLE | 100% | 0.112 | 0.182 |
| `oreb_pct` | DOUBLE | 100% | 0.216 | 0.388 |
| `opp_efg_pct` | DOUBLE | 100% | 0.477 | 0.578 |
| `opp_fta_rate` | DOUBLE | 100% | 0.189 | 0.351 |
| `opp_tov_pct` | DOUBLE | 100% | 0.115 | 0.183 |
| `opp_oreb_pct` | DOUBLE | 100% | 0.225 | 0.363 |

## team_game_log

One row per team and game: box score of every regular-season game.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `season_id` | VARCHAR | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `game_id` | VARCHAR | 100% |  |  |
| `game_date` | DATE | 100% |  |  |
| `matchup` | VARCHAR | 100% |  |  |
| `wl` | VARCHAR | 100% |  |  |
| `min` | BIGINT | 100% | 168 | 340 |
| `fgm` | BIGINT | 100% | 19 | 65 |
| `fga` | BIGINT | 100% | 60 | 128 |
| `fg_pct` | DOUBLE | 100% | 0.269 | 0.689 |
| `fg3m` | BIGINT | 100% | 0 | 29 |
| `fg3a` | BIGINT | 100% | 4 | 70 |
| `fg3_pct` | DOUBLE | 100% | 0 | 0.842 |
| `ftm` | BIGINT | 100% | 0 | 47 |
| `fta` | BIGINT | 100% | 0 | 64 |
| `ft_pct` | DOUBLE | 100% | 0.143 | 1 |
| `oreb` | BIGINT | 100% | 0 | 29 |
| `dreb` | BIGINT | 100% | 14 | 60 |
| `reb` | BIGINT | 100% | 20 | 74 |
| `ast` | BIGINT | 100% | 7 | 50 |
| `stl` | BIGINT | 100% | 0 | 22 |
| `blk` | BIGINT | 100% | 0 | 20 |
| `tov` | BIGINT | 100% | 1 | 31 |
| `pf` | BIGINT | 100% | 4 | 42 |
| `pts` | BIGINT | 100% | 64 | 176 |
| `plus_minus` | BIGINT | 100% | -73 | 73 |
| `video_available` | BIGINT | 100% | 0 | 2 |

## team_hustle

Hustle stats: contested shots, deflections, screen assists, box-outs.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `min` | DOUBLE | 100% | 45 | 3984 |
| `contested_shots` | BIGINT | 100% | 30 | 6082 |
| `contested_shots_2pt` | BIGINT | 100% | 22 | 4028 |
| `contested_shots_3pt` | BIGINT | 100% | 4 | 2372 |
| `deflections` | BIGINT | 100% | 5 | 1751 |
| `charges_drawn` | BIGINT | 100% | 0 | 118 |
| `screen_assists` | BIGINT | 100% | 2 | 1070 |
| `screen_ast_pts` | BIGINT | 100% | 4 | 2484 |
| `off_loose_balls_recovered` | BIGINT | 100% | 0 | 365 |
| `def_loose_balls_recovered` | BIGINT | 100% | 0 | 455 |
| `loose_balls_recovered` | BIGINT | 100% | 2 | 790 |
| `pct_loose_balls_recovered_off` | DOUBLE | 100% | 0 | 0.646 |
| `pct_loose_balls_recovered_def` | DOUBLE | 100% | 0 | 0.661 |
| `off_boxouts` | BIGINT | 100% | 0 | 652 |
| `def_boxouts` | BIGINT | 100% | 0 | 2342 |
| `box_outs` | BIGINT | 100% | 0 | 2713 |
| `pct_box_outs_off` | DOUBLE | 100% | 0 | 0.374 |
| `pct_box_outs_def` | DOUBLE | 100% | 0 | 0.944 |

## team_misc

Points in the paint, fast-break, second-chance and off-turnover points, own and opponent.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `pts_off_tov` | DOUBLE | 100% | 335 | 1806 |
| `pts_2nd_chance` | DOUBLE | 100% | 270 | 1533 |
| `pts_fb` | DOUBLE | 100% | 213 | 1851 |
| `pts_paint` | DOUBLE | 100% | 824 | 4800 |
| `opp_pts_off_tov` | DOUBLE | 100% | 329 | 1790 |
| `opp_pts_2nd_chance` | DOUBLE | 100% | 229 | 1485 |
| `opp_pts_fb` | DOUBLE | 100% | 242 | 1594 |
| `opp_pts_paint` | DOUBLE | 100% | 852 | 4792 |

## team_opponent

Box score totals allowed to opponents.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 1013 | 4001 |
| `opp_fgm` | DOUBLE | 100% | 812 | 3780 |
| `opp_fga` | DOUBLE | 100% | 1741 | 7791 |
| `opp_fg_pct` | DOUBLE | 100% | 0.414 | 0.507 |
| `opp_fg3m` | DOUBLE | 100% | 258 | 1255 |
| `opp_fg3a` | DOUBLE | 100% | 722 | 3403 |
| `opp_fg3_pct` | DOUBLE | 100% | 0.324 | 0.398 |
| `opp_ftm` | DOUBLE | 100% | 328 | 1868 |
| `opp_fta` | DOUBLE | 100% | 430 | 2387 |
| `opp_ft_pct` | DOUBLE | 100% | 0.731 | 0.811 |
| `opp_oreb` | DOUBLE | 100% | 199 | 1077 |
| `opp_dreb` | DOUBLE | 100% | 630 | 3091 |
| `opp_reb` | DOUBLE | 100% | 833 | 4013 |
| `opp_ast` | DOUBLE | 100% | 523 | 2519 |
| `opp_tov` | DOUBLE | 100% | 297 | 1396 |
| `opp_stl` | DOUBLE | 100% | 145 | 888 |
| `opp_blk` | DOUBLE | 100% | 88 | 535 |
| `opp_blka` | DOUBLE | 100% | 76 | 612 |
| `opp_pf` | DOUBLE | 100% | 433 | 1969 |
| `opp_pfd` | DOUBLE | 100% | 407 | 2030 |
| `opp_pts` | DOUBLE | 100% | 2303 | 1.033e+04 |
| `plus_minus` | DOUBLE | 100% | -1055 | 1020 |

## team_scoring

How points are scored: share by shot type and share of assisted/unassisted makes.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `w_pct` | DOUBLE | 100% | 0.091 | 0.89 |
| `min` | DOUBLE | 100% | 48 | 48.8 |
| `pct_fga_2pt` | DOUBLE | 100% | 0.464 | 0.811 |
| `pct_fga_3pt` | DOUBLE | 100% | 0.189 | 0.536 |
| `pct_pts_2pt` | DOUBLE | 100% | 0.406 | 0.666 |
| `pct_pts_2pt_mr` | DOUBLE | 100% | 0.027 | 0.235 |
| `pct_pts_3pt` | DOUBLE | 100% | 0.163 | 0.458 |
| `pct_pts_fb` | DOUBLE | 100% | 0.076 | 0.195 |
| `pct_pts_ft` | DOUBLE | 100% | 0.124 | 0.216 |
| `pct_pts_off_tov` | DOUBLE | 100% | 0.114 | 0.198 |
| `pct_pts_paint` | DOUBLE | 100% | 0.335 | 0.51 |
| `pct_ast_2pm` | DOUBLE | 100% | 0.372 | 0.656 |
| `pct_uast_2pm` | DOUBLE | 100% | 0.344 | 0.628 |
| `pct_ast_3pm` | DOUBLE | 100% | 0.626 | 0.954 |
| `pct_uast_3pm` | DOUBLE | 100% | 0.046 | 0.374 |
| `pct_ast_fgm` | DOUBLE | 100% | 0.472 | 0.714 |
| `pct_uast_fgm` | DOUBLE | 100% | 0.286 | 0.528 |

## team_shot_zones

Shot attempts and makes by court zone (restricted area, paint, mid-range...).

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `restricted_area_fgm` | BIGINT | 100% | 255 | 1899 |
| `restricted_area_fga` | BIGINT | 100% | 372 | 2938 |
| `restricted_area_fg_pct` | DOUBLE | 100% | 0.556 | 0.744 |
| `in_the_paint_non_ra_fgm` | BIGINT | 100% | 86 | 931 |
| `in_the_paint_non_ra_fga` | BIGINT | 100% | 243 | 2037 |
| `in_the_paint_non_ra_fg_pct` | DOUBLE | 100% | 0.323 | 0.514 |
| `mid_range_fgm` | BIGINT | 100% | 37 | 946 |
| `mid_range_fga` | BIGINT | 100% | 92 | 2277 |
| `mid_range_fg_pct` | DOUBLE | 100% | 0.308 | 0.505 |
| `left_corner_3_fgm` | BIGINT | 100% | 32 | 221 |
| `left_corner_3_fga` | BIGINT | 100% | 74 | 512 |
| `left_corner_3_fg_pct` | DOUBLE | 100% | 0.289 | 0.477 |
| `right_corner_3_fgm` | BIGINT | 100% | 20 | 209 |
| `right_corner_3_fga` | BIGINT | 100% | 64 | 551 |
| `right_corner_3_fg_pct` | DOUBLE | 100% | 0.273 | 0.481 |
| `above_the_break_3_fgm` | BIGINT | 100% | 155 | 1152 |
| `above_the_break_3_fga` | BIGINT | 100% | 459 | 3159 |
| `above_the_break_3_fg_pct` | DOUBLE | 100% | 0.308 | 0.419 |
| `backcourt_fgm` | BIGINT | 100% | 0 | 3 |
| `backcourt_fga` | BIGINT | 100% | 0 | 38 |
| `backcourt_fg_pct` | DOUBLE | 100% | 0 | 1 |
| `corner_3_fgm` | BIGINT | 100% | 56 | 409 |
| `corner_3_fga` | BIGINT | 100% | 147 | 1015 |
| `corner_3_fg_pct` | DOUBLE | 100% | 0.301 | 0.467 |

## team_shot_zones_opponent

Opponent shot attempts and makes by court zone.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_name` | VARCHAR | 100% |  |  |
| `restricted_area_opp_fgm` | DOUBLE | 100% | 261 | 1744 |
| `restricted_area_opp_fga` | DOUBLE | 100% | 366 | 2716 |
| `restricted_area_opp_fg_pct` | DOUBLE | 100% | 0.552 | 0.751 |
| `in_the_paint_non_ra_opp_fgm` | DOUBLE | 100% | 112 | 932 |
| `in_the_paint_non_ra_opp_fga` | DOUBLE | 100% | 301 | 1957 |
| `in_the_paint_non_ra_opp_fg_pct` | DOUBLE | 100% | 0.359 | 0.537 |
| `mid_range_opp_fgm` | DOUBLE | 100% | 49 | 769 |
| `mid_range_opp_fga` | DOUBLE | 100% | 132 | 1929 |
| `mid_range_opp_fg_pct` | DOUBLE | 100% | 0.352 | 0.482 |
| `left_corner_3_opp_fgm` | DOUBLE | 100% | 23 | 206 |
| `left_corner_3_opp_fga` | DOUBLE | 100% | 88 | 510 |
| `left_corner_3_opp_fg_pct` | DOUBLE | 100% | 0.261 | 0.479 |
| `right_corner_3_opp_fgm` | DOUBLE | 100% | 25 | 186 |
| `right_corner_3_opp_fga` | DOUBLE | 100% | 66 | 486 |
| `right_corner_3_opp_fg_pct` | DOUBLE | 100% | 0.253 | 0.474 |
| `above_the_break_3_opp_fgm` | DOUBLE | 100% | 157 | 923 |
| `above_the_break_3_opp_fga` | DOUBLE | 100% | 519 | 2606 |
| `above_the_break_3_opp_fg_pct` | DOUBLE | 100% | 0.303 | 0.406 |
| `backcourt_opp_fgm` | DOUBLE | 100% | 0 | 4 |
| `backcourt_opp_fga` | DOUBLE | 100% | 0 | 28 |
| `backcourt_opp_fg_pct` | DOUBLE | 100% | 0 | 1 |
| `corner_3_opp_fgm` | DOUBLE | 100% | 48 | 383 |
| `corner_3_opp_fga` | DOUBLE | 100% | 168 | 995 |
| `corner_3_opp_fg_pct` | DOUBLE | 100% | 0.257 | 0.458 |

## team_structure

Roster structure per team and season, from per-team player stats (formulas in warehouse/derived.py). Context, not playing style (decision #19).

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `usage_concentration` | DOUBLE | 100% | 0.05556 | 0.1455 |
| `top2_shot_share` | DOUBLE | 100% | 0.1694 | 0.4406 |
| `top_player_play_share` | DOUBLE | 100% | 0.08969 | 0.2956 |
| `rotation_depth` | DOUBLE | 100% | 9.001 | 18.89 |
| `bench_minutes_share` | DOUBLE | 100% | 0.3231 | 0.6296 |
| `minutes_weighted_age` | DOUBLE | 100% | 22.67 | 31.02 |
| `continuity` | DOUBLE | 92% | 0.1418 | 0.9888 |

## tracking_catch_shoot

Catch-and-shoot attempts and efficiency.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 5065 | 2e+04 |
| `catch_shoot_fgm` | BIGINT | 100% | 178 | 1050 |
| `catch_shoot_fga` | BIGINT | 100% | 488 | 2874 |
| `catch_shoot_fg_pct` | DOUBLE | 100% | 0.329 | 0.438 |
| `catch_shoot_pts` | BIGINT | 100% | 516 | 3097 |
| `catch_shoot_fg3m` | BIGINT | 100% | 160 | 1001 |
| `catch_shoot_fg3a` | BIGINT | 100% | 450 | 2758 |
| `catch_shoot_fg3_pct` | DOUBLE | 100% | 0.326 | 0.428 |
| `catch_shoot_efg_pct` | DOUBLE | 100% | 0.46 | 0.63 |

## tracking_defense

Rim protection and defended shots.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `stl` | BIGINT | 100% | 149 | 856 |
| `blk` | BIGINT | 100% | 76 | 612 |
| `dreb` | BIGINT | 100% | 602 | 3316 |
| `def_rim_fgm` | BIGINT | 100% | 233 | 1786 |
| `def_rim_fga` | BIGINT | 100% | 391 | 2664 |
| `def_rim_fg_pct` | DOUBLE | 100% | 0.536 | 0.706 |

## tracking_drives

Drives to the basket and what they produce.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `drives` | BIGINT | 100% | 916 | 7093 |
| `drive_fgm` | BIGINT | 100% | 174 | 1342 |
| `drive_fga` | BIGINT | 100% | 362 | 2615 |
| `drive_fg_pct` | DOUBLE | 100% | 0.39 | 0.552 |
| `drive_ftm` | BIGINT | 100% | 100 | 758 |
| `drive_fta` | BIGINT | 100% | 118 | 950 |
| `drive_ft_pct` | DOUBLE | 100% | 0.677 | 0.885 |
| `drive_pts` | BIGINT | 100% | 479 | 3340 |
| `drive_pts_pct` | DOUBLE | 100% | 0.386 | 0.683 |
| `drive_passes` | BIGINT | 100% | 380 | 3596 |
| `drive_passes_pct` | DOUBLE | 100% | 0.259 | 0.536 |
| `drive_ast` | BIGINT | 100% | 84 | 691 |
| `drive_ast_pct` | DOUBLE | 100% | 0.07 | 0.125 |
| `drive_tov` | BIGINT | 100% | 50 | 488 |
| `drive_tov_pct` | DOUBLE | 100% | 0.039 | 0.086 |
| `drive_pf` | BIGINT | 100% | 83 | 634 |
| `drive_pf_pct` | DOUBLE | 100% | 0.043 | 0.11 |

## tracking_paint_touch

Touches in the paint and their outcomes.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `touches` | BIGINT | 100% | 7660 | 38939 |
| `paint_touches` | BIGINT | 100% | 464 | 3313 |
| `paint_touch_fgm` | BIGINT | 100% | 83 | 951 |
| `paint_touch_fga` | BIGINT | 100% | 130 | 1401 |
| `paint_touch_fg_pct` | DOUBLE | 100% | 0.549 | 0.749 |
| `paint_touch_ftm` | BIGINT | 100% | 26 | 374 |
| `paint_touch_fta` | BIGINT | 100% | 35 | 526 |
| `paint_touch_ft_pct` | DOUBLE | 100% | 0.545 | 0.886 |
| `paint_touch_pts` | BIGINT | 100% | 196 | 2212 |
| `paint_touch_pts_pct` | DOUBLE | 100% | 0.381 | 1.061 |
| `paint_touch_passes` | BIGINT | 100% | 72 | 861 |
| `paint_touch_passes_pct` | DOUBLE | 100% | 0.137 | 0.364 |
| `paint_touch_ast` | BIGINT | 100% | 10 | 140 |
| `paint_touch_ast_pct` | DOUBLE | 100% | 0.019 | 0.074 |
| `paint_touch_tov` | BIGINT | 100% | 9 | 142 |
| `paint_touch_tov_pct` | DOUBLE | 100% | 0.012 | 0.076 |
| `paint_touch_fouls` | BIGINT | 100% | 24 | 330 |
| `paint_touch_fouls_pct` | DOUBLE | 100% | 0.047 | 0.116 |

## tracking_passing

Passes made/received, potential and secondary assists.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `passes_made` | BIGINT | 100% | 5755 | 28897 |
| `passes_received` | BIGINT | 100% | 5755 | 28895 |
| `ast` | BIGINT | 100% | 466 | 2542 |
| `ft_ast` | BIGINT | 100% | 0 | 271 |
| `secondary_ast` | BIGINT | 100% | 61 | 575 |
| `potential_ast` | BIGINT | 100% | 897 | 4978 |
| `ast_pts_created` | BIGINT | 100% | 1243 | 6401 |
| `ast_adj` | BIGINT | 100% | 586 | 3137 |
| `ast_to_pass_pct` | DOUBLE | 100% | 0.054 | 0.107 |
| `ast_to_pass_pct_adj` | DOUBLE | 100% | 0.068 | 0.129 |

## tracking_possessions

Touches, time of possession, seconds per touch.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `points` | BIGINT | 100% | 2156 | 10110 |
| `touches` | BIGINT | 100% | 7660 | 38939 |
| `front_ct_touches` | BIGINT | 100% | 4124 | 24174 |
| `time_of_poss` | DOUBLE | 100% | 319.3 | 1825 |
| `avg_sec_per_touch` | DOUBLE | 100% | 2.22 | 3.54 |
| `avg_drib_per_touch` | DOUBLE | 100% | 1.7 | 2.91 |
| `pts_per_touch` | DOUBLE | 100% | 0.209 | 0.34 |
| `elbow_touches` | BIGINT | 100% | 143 | 2000 |
| `post_touches` | BIGINT | 100% | 53 | 2273 |
| `paint_touches` | BIGINT | 100% | 464 | 3313 |
| `pts_per_elbow_touch` | DOUBLE | 100% | 0.313 | 0.838 |
| `pts_per_post_touch` | DOUBLE | 100% | 0.123 | 0.8 |
| `pts_per_paint_touch` | DOUBLE | 100% | 0.381 | 1.061 |

## tracking_post_touch

Post-up touches and their outcomes.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `touches` | BIGINT | 100% | 7660 | 38939 |
| `post_touches` | BIGINT | 100% | 53 | 2273 |
| `post_touch_fgm` | BIGINT | 100% | 4 | 430 |
| `post_touch_fga` | BIGINT | 100% | 21 | 977 |
| `post_touch_fg_pct` | DOUBLE | 100% | 0.19 | 0.607 |
| `post_touch_ftm` | BIGINT | 100% | 1 | 205 |
| `post_touch_fta` | BIGINT | 100% | 2 | 260 |
| `post_touch_ft_pct` | DOUBLE | 100% | 0.375 | 1 |
| `post_touch_pts` | BIGINT | 100% | 9 | 1085 |
| `post_touch_pts_pct` | DOUBLE | 100% | 0.123 | 0.8 |
| `post_touch_passes` | BIGINT | 100% | 23 | 810 |
| `post_touch_passes_pct` | DOUBLE | 100% | 0.174 | 0.746 |
| `post_touch_ast` | BIGINT | 100% | 5 | 236 |
| `post_touch_ast_pct` | DOUBLE | 100% | 0.033 | 0.166 |
| `post_touch_tov` | BIGINT | 100% | 2 | 143 |
| `post_touch_tov_pct` | DOUBLE | 100% | 0.033 | 0.13 |
| `post_touch_fouls` | BIGINT | 100% | 2 | 129 |
| `post_touch_fouls_pct` | DOUBLE | 100% | 0.008 | 0.131 |

## tracking_pull_up

Pull-up attempts and efficiency.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 21 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 5065 | 2e+04 |
| `pull_up_fgm` | BIGINT | 100% | 121 | 1000 |
| `pull_up_fga` | BIGINT | 100% | 351 | 2485 |
| `pull_up_fg_pct` | DOUBLE | 100% | 0.315 | 0.449 |
| `pull_up_pts` | BIGINT | 100% | 309 | 2432 |
| `pull_up_fg3m` | BIGINT | 100% | 46 | 586 |
| `pull_up_fg3a` | BIGINT | 100% | 151 | 1718 |
| `pull_up_fg3_pct` | DOUBLE | 100% | 0.249 | 0.399 |
| `pull_up_efg_pct` | DOUBLE | 100% | 0.373 | 0.509 |

## tracking_rebounding

Rebound chances, contested rebounds.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4548 | 1.941e+04 |
| `oreb` | BIGINT | 100% | 201 | 1233 |
| `oreb_contest` | BIGINT | 100% | 128 | 755 |
| `oreb_uncontest` | BIGINT | 100% | 73 | 492 |
| `oreb_contest_pct` | DOUBLE | 100% | 0.474 | 0.659 |
| `oreb_chances` | BIGINT | 100% | 434 | 2845 |
| `oreb_chance_pct` | DOUBLE | 100% | 0.301 | 0.669 |
| `oreb_chance_defer` | BIGINT | 100% | 30 | 261 |
| `oreb_chance_pct_adj` | DOUBLE | 100% | 0.309 | 0.739 |
| `avg_oreb_dist` | DOUBLE | 100% | 6.4 | 9.5 |
| `dreb` | BIGINT | 100% | 602 | 3315 |
| `dreb_contest` | BIGINT | 100% | 145 | 836 |
| `dreb_uncontest` | BIGINT | 100% | 442 | 2615 |
| `dreb_contest_pct` | DOUBLE | 100% | 0.191 | 0.354 |
| `dreb_chances` | BIGINT | 100% | 1121 | 5287 |
| `dreb_chance_pct` | DOUBLE | 100% | 0.507 | 0.784 |
| `dreb_chance_defer` | BIGINT | 100% | 215 | 843 |
| `dreb_chance_pct_adj` | DOUBLE | 100% | 0.587 | 0.952 |
| `avg_dreb_dist` | DOUBLE | 100% | 5.6 | 7 |
| `reb` | BIGINT | 100% | 829 | 4077 |
| `reb_contest` | BIGINT | 100% | 273 | 1519 |
| `reb_uncontest` | BIGINT | 100% | 523 | 2908 |
| `reb_contest_pct` | DOUBLE | 100% | 0.268 | 0.427 |
| `reb_chances` | BIGINT | 100% | 1587 | 7719 |
| `reb_chance_pct` | DOUBLE | 100% | 0.477 | 0.736 |
| `reb_chance_defer` | BIGINT | 100% | 280 | 1104 |
| `reb_chance_pct_adj` | DOUBLE | 100% | 0.509 | 0.877 |
| `avg_reb_dist` | DOUBLE | 100% | 5.9 | 7.4 |

## tracking_speed_distance

Distance run and average speed.

| Column | Type | Filled | Min | Max |
|---|---|---|---|---|
| `season` | VARCHAR | 100% |  |  |
| `season_type` | VARCHAR | 100% |  |  |
| `snapshot_date` | TIMESTAMP_S | 100% |  |  |
| `team_id` | BIGINT | 100% | 1610612737 | 1610612766 |
| `team_abbreviation` | VARCHAR | 100% |  |  |
| `team_name` | VARCHAR | 100% |  |  |
| `gp` | BIGINT | 100% | 20 | 82 |
| `w` | BIGINT | 100% | 2 | 73 |
| `l` | BIGINT | 100% | 5 | 72 |
| `min` | DOUBLE | 100% | 4850 | 2e+04 |
| `dist_feet` | DOUBLE | 100% | 1.8e+06 | 8.242e+06 |
| `dist_miles` | DOUBLE | 100% | 341 | 1561 |
| `dist_miles_off` | DOUBLE | 100% | 179.6 | 844.1 |
| `dist_miles_def` | DOUBLE | 100% | 161.4 | 729.1 |
| `avg_speed` | DOUBLE | 100% | 3.96 | 4.61 |
| `avg_speed_off` | DOUBLE | 100% | 4.19 | 5.19 |
| `avg_speed_def` | DOUBLE | 100% | 3.69 | 4.26 |

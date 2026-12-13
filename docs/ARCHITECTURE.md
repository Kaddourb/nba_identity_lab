# Architecture

## Overview

```
 ① Ingestion          ② Warehouse (SQL)        ③ Statistical engine         ④ App
 nba_api        →     DuckDB              →    metrics → z-scores      →    Streamlit
 (local cache)        raw → staging →          → percentiles → composites   (team pages)
                      marts                    → archetypes → badges
                                               → confidence
                                                     ↑
                                      ⑤ Methodology config (YAML)
                                         readable & editable by the product owner
```

Every layer only reads the output of the previous one. That keeps each step testable on its own and
makes every result traceable back to the raw data.

## Layers

| Layer | Location | Status | Responsibility |
|---|---|---|---|
| Ingestion | `src/nba_identity_lab/ingestion/` | ✅ Phase 1 | Call `nba_api` politely (rate limiting, retries), store raw dated snapshots under `data/raw/`. |
| Warehouse | `src/nba_identity_lab/warehouse/` | ✅ Phase 1 | Rebuild DuckDB from snapshots (`raw → staging`), data-quality checks, data dictionary. |
| Methodology | `config/` | Phase 2 | YAML catalog of metrics (dimension, style/performance tag, direction, weight) and archetype/badge rules. `config/pipeline.yaml` already holds the ingestion settings. |
| Engine | `src/nba_identity_lab/engine/` | 🚧 Phase 3 (scores ✅) | Pure Python, deterministic: per-season normalization, composite scores, rule-based archetypes and badges, confidence levels, and the evidence behind each result. |
| App | `app/` | Phase 4 | Streamlit interface reading the engine's outputs. |

Folders are created when their phase starts, not before.

## Data pipeline (phase 1)

```
nba-identity-lab ingest      stats.nba.com → data/raw/<season_type>/<season>/<dataset>/<variant>/<date>.json
nba-identity-lab build       data/raw → data/warehouse.duckdb  (schemas raw, staging)
nba-identity-lab check       data-quality checks on staging (exit code 1 on failure)
nba-identity-lab dictionary  regenerate docs/DATA_DICTIONARY.md
```

- **Catalog.** Every dataset is declared once in `ingestion/catalog.py`: endpoint, parameters,
  grain, description. 24 datasets, 75 requests per season (including one per team for per-team
  player stats, decision #20). All requests ask for season **totals**.
- **Derived tables.** After staging, `build` computes `staging.team_derived` (cross-table team
  metrics) and `staging.team_structure` (roster structure from per-team player stats), with their
  SQL formulas in `warehouse/derived.py`.
- **Snapshots.** Raw responses are saved as-is, one file per request and per day, and never modified.
  Completed seasons are downloaded once; the current season at most once a day. The snapshot date
  says exactly which data a profile is based on.
- **Warehouse.** A derived artifact, rebuilt from scratch from the latest snapshots on every `build`
  (written to a temporary file, then swapped in). `raw.*` keeps NBA.com column names; `staging.*`
  uses `snake_case`, drops NBA.com rank columns, types dates, and adds `staging.dim_team`.
- **Checks.** Coverage (30 teams per season), unique keys, games played consistent across tables,
  game log adding up to season totals, `*_pct` columns within [0, 1], offensive play-type shares
  summing to ~100%. `fail` = do not use; `warn` = source limitation to review and document.
- **Tests** run on small synthetic responses with the real structure: no network, no NBA data in Git.

## Engine (phase 3)

`nba-identity-lab build` ends by computing the team profiles from `config/methodology.yaml` into the
`marts` schema of the warehouse:

| Table | One row per | Content |
|---|---|---|
| `marts.metric_values` | team, season, metric | raw value, z-score within the season, percentile |
| `marts.scores` | team, season, score | style, facet, performance and context scores, percentile, missing inputs |
| `marts.score_components` | score, metric | normalized weight and sign of every scored metric, plus evidence metrics |
| `marts.archetypes` | team, season, family | offensive / defensive archetype, rule applied, evidence (percentiles vs thresholds) |
| `marts.badges` | badge earned | family, badge, score, percentile, side, threshold |
| `marts.reliability` | metric or score, cutoff | correlation between the value after N games and at season end (when cutoff data exists) |
| `marts.noise_model_check` | cutoff | three-point rate reliability observed vs noise model, and the resulting noise inflation |
| `marts.confidence` | team, current season, score | games played, interpolated reliability, level (high / medium / low) |
| `marts.card_ratings` | team, season, card | team-page card rating (1-99), tier, rank in the season (decision #27) |
| `marts.card_stats` | team, season, card, stat | weight, direction, z-score and the number shown on the card |

Joining the three answers "why this score?": which metrics, with which weights, and the team's
value on each. `extract.py` reads the metrics (per-100 normalization, filters, unreliable seasons),
`scoring.py` computes z-scores, scores and percentiles, `marts.py` writes the tables.

## App (phase 4)

`nba-identity-lab export` (also run at the end of `build`) writes the app's display-ready tables to
`app/data/*.parquet` (about 300 KB: teams, cards, card stats, badges, style DNA, verdicts, rating
weights). These computed results are committed, unlike the raw data, so the deployed app can read
them (decision #31); refresh them with `ingest`, `build` and a commit.
The Streamlit app (`app/streamlit_app.py`) reads only these files, never the warehouse, so it can
later be deployed without the raw data. `nba_identity_lab/app/data.py` shapes one team page as JSON;
`nba_identity_lab/app/team_page.html` renders it (cards, radar, badges, verdicts) in an embedded page, so the
interactions (click a stat, Style DNA) run in the browser without reloading Streamlit.

Navigation (`app/streamlit_app.py`): a **Teams** section with the Team page (`app/team.py`, default)
the League page (`app/league.py`) and the Compare page (`app/compare.py`, URL parameter `vs` for
the second team); an **About** section with the Methodology page (`app/methodology.py`), generated
from `config/methodology.yaml` and the exported rating weights so that it always matches the engine;
a **Players** section will be added later. The season and
team live in the URL (`?season=2026-27&team=SAS`), so a page can link to another: clicking a team
on the League page opens its team page. Shared helpers: `nba_identity_lab/app/ui.py`.

## Exploring the data with Claude (MCP)

`src/nba_identity_lab/mcp_server.py` is a small [MCP](https://modelcontextprotocol.io) server,
declared in `.mcp.json`, that Claude Code starts automatically in this folder. It gives Claude three
tools on the warehouse: `list_tables`, `describe_table` and `run_query` (SQL, up to 200 rows).

Safety (`warehouse/query.py`, covered by tests):

- every call opens a short-lived **read-only** connection: no query can modify the warehouse;
- external file access is disabled and locked: no query can read or write other files;
- no lock is held between calls, so `build` can replace the warehouse at any time.

A custom server was preferred to the generic `mcp-server-motherduck`: that one keeps a read-write
connection open, which would lock the file and block `build`.

## Technology choices

| Need | Choice | Why | Alternatives considered |
|---|---|---|---|
| Language | Python 3.12 | Standard for data work; one language for everything | — |
| Project & dependencies | uv | Fast, reproducible (`uv.lock`), one tool | pip + venv, Poetry |
| Storage & SQL | DuckDB | Analytical SQL in a single file, no server | PostgreSQL (too heavy), SQLite (weaker for analytics) |
| Data source | nba_api | Free, rich (advanced, tracking, play types, hustle) | Basketball-Reference scraping (terms of use, fragile) |
| Config validation | pydantic + PyYAML | Methodology files are checked on load: a typo fails loudly | Plain dicts |
| Interface | Streamlit | Web app in pure Python, free hosting for the demo | Dash, React (much more work) |
| Quality | pytest, ruff, GitHub Actions | Tests and lint on every push and pull request | — |

## Known technical constraints

- `stats.nba.com` is unofficial, rate-limited and often blocks cloud servers. Hence a local cache and
  ingestion run from a local machine; the hosted demo will use precomputed outputs.
- Endpoint schemas can change: ingestion validates columns and fails loudly.
- Data availability depends on the era (tracking data from 2013-14, play types from 2015-16),
  which matters for the future Career mode.

## Known data limitations (found by the phase 1 checks)

| Limitation | Evidence | Consequence for the engine |
|---|---|---|
| **Hustle stats are unusable in 2015-16** | Only 15 teams, 45 to 101 minutes each (vs ~3,950 for a full season) | Hustle metrics start in **2016-17** |
| **Player tracking misses a few games** | 74 of 360 team-seasons have 1 to 3 games fewer than the box score (e.g. 79 of 82) | Normalize tracking totals by tracking's **own** games/minutes, never by box-score possessions |
| Tracking `min` is player-minutes | ~19,700 per season (5 players x ~3,950) | Divide by 5 before comparing with team minutes |
| Shortened seasons | 2019-20 (COVID suspension, 63-75 games) and 2020-21 (72 games) | Rates are comparable; totals are not. Relevant for calibration and Career mode |
| `*_pct` columns that are not 0-1 shares | eFG% / TS% reach 1.5 on tiny player samples; `paint_touch_pts_pct` is points per touch; some TOV% are on 0-100 | Documented exceptions in `warehouse/checks.py`; small player samples need a minimum-minutes filter |
| **Box-outs are 0 before 2017-18** | Every team has 0 box-outs in 2016-17 (hustle) | A within-season z-score is undefined for those seasons: box-out metrics are excluded from 2016-17 fits; box-outs are not used in card ratings |

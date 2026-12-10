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

| Layer | Location (planned) | Responsibility |
|---|---|---|
| Ingestion | `src/nba_identity_lab/ingestion/` | Call `nba_api` politely (rate limiting, retries), cache raw responses under `data/raw/`, record snapshot dates for reproducibility. |
| Warehouse | `src/nba_identity_lab/warehouse/` + `sql/` | Load raw data into DuckDB; SQL transformations `raw → staging → marts`; data-quality checks. |
| Methodology | `config/` | YAML catalog of metrics (dimension, style/performance tag, direction, weight) and archetype/badge rules. |
| Engine | `src/nba_identity_lab/engine/` | Pure Python, deterministic: per-season normalization, composite scores, rule-based archetypes and badges, confidence levels, and the evidence behind each result. |
| App | `app/` | Streamlit interface reading the engine's outputs. |

Folders are created when their phase starts, not before.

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
- Data availability depends on the era (tracking data from 2013-14, play types and hustle from 2015-16),
  which matters for the future Career mode.

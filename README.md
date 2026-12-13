# NBA Identity Lab

> Turning NBA team statistics into explainable play-style identities.

**Status:** ✅ Phase 4 (app). Four pages: Team, League, Compare and Methodology, for every season
since 2015-16. A players part comes next.

**Live app:** [nba-identity-lab.streamlit.app](https://nba-identity-lab.streamlit.app/)

## What it is

NBA Identity Lab describes **how** each NBA franchise plays: what characterizes it, its strengths and
weaknesses, and how its identity changes from season to season.

It is not a power ranking. A team can have a very strong offensive identity without being efficient,
so the project keeps two things apart:

- **Style**: what a team does (shot diet, pace, ball movement…).
- **Performance**: how well it does it (efficiency, results).

### Six dimensions

| Dimension | Question it answers |
|---|---|
| Offensive Identity | How does the team create and take its shots? |
| Defensive Identity | What does it allow, and what does it take away? |
| Pace & Transition | How fast does it play, and how much does it run? |
| Ball Movement | Does the ball move, or does it stick? |
| Physicality & Rebounding | Does it win the paint and the glass? |
| Team Structure | Is production shared or concentrated? |

### Three analysis modes (progressive)

- **Current Identity**: the current season.
- **Recent Identity**: current + previous season.
- **Career Identity**: the franchise's identity over many seasons.

### Principles

- A **deterministic, explainable** statistical engine produces every profile, archetype and badge.
- Every result can be traced back to concrete numbers ("why this badge?").
- The methodology (metrics, weights, thresholds) lives in readable configuration files, not hidden in code.
- An LLM may at most rephrase computed results. It never invents numbers or assigns archetypes.

## Roadmap

| Phase | Content | Status |
|---|---|---|
| 0 | Foundations: project skeleton, tooling, CI, documentation | ✅ |
| 1 | Data: ingestion, DuckDB warehouse, data dictionary, quality checks | ✅ |
| 2 | Methodology: metric catalog, normalization, the six dimensions ([METHODOLOGY.md](docs/METHODOLOGY.md)) | ✅ |
| 3 | Engine: scores, confidence, archetypes and badges | ✅ |
| 4 | App: Streamlit (Team, League, Compare, Methodology), overall team rating, archetypes by profile | ✅ |
| 5+ | Players part, Recent and Career modes, optional LLM narration | ⏳ |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/DECISIONS.md](docs/DECISIONS.md).

## Getting started

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync               # create the environment and install dependencies
uv run pytest         # run the tests
uv run ruff check .   # lint

uv run nba-identity-lab ingest       # download 2015-16 → current season (~40 min the first time)
uv run nba-identity-lab build        # build the warehouse and compute the team profiles
uv run nba-identity-lab check        # data-quality checks
uv run nba-identity-lab dictionary   # regenerate docs/DATA_DICTIONARY.md

uv run streamlit run app/streamlit_app.py   # the app, on http://localhost:8501
```

The app needs no download: it reads the computed tables committed in `app/data/`.

## Data

Statistics come from NBA.com through the community library
[`nba_api`](https://github.com/swar/nba_api). Raw NBA data is **not** redistributed in this repository:
it is downloaded locally into `data/`, which is ignored by Git. Only the app's computed results
(ratings, percentiles, badges; `app/data/`, about 300 KB) are committed (decision #31).

Seasons 2015-16 to the current one, regular season only. See
[docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for every table and column.

## License

Code released under the [MIT License](LICENSE). NBA data belongs to its respective owners.

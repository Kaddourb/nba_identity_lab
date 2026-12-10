# Decision log

Validated decisions, newest last. Each entry says what was decided, why, and what was rejected.

| # | Date | Decision | Why | Rejected alternatives |
|---|---|---|---|---|
| 1 | 2026-12-10 | Scope starts with **teams**, not players | Clearer first product; team stats are more stable | Players first |
| 2 | 2026-12-10 | **Style and performance** are measured separately | A team can have a strong identity without being efficient | A single "quality" ranking |
| 3 | 2026-12-10 | Stack: Python, uv, DuckDB, Streamlit, methodology in YAML | Simple, free, reproducible; the product owner can read the methodology without reading code | PostgreSQL, React front-end |
| 4 | 2026-12-10 | **MVP** = Current Identity on 2025-26 (complete) and 2026-27 (in progress) | One complete season for stability, one live season to show confidence handling | Recent and Career modes in the MVP |
| 5 | 2026-12-10 | Archetypes assigned by **explicit rules and thresholds** | Fully explainable; clustering may only be used as exploration to inform the rules | Automatic clustering |
| 6 | 2026-12-10 | Raw NBA data is not committed to the repository | Data rights; reproducibility comes from code + snapshot dates | Committing raw data |
| 7 | 2026-12-10 | Code, documentation and the final product (app/site) in **English**; conversation with Claude in French | International portfolio and audience | All French |
| 8 | 2026-12-10 | Ingest seasons **2015-16 to 2026-27**. A team profile only uses its own season; history is used **only to calibrate and validate** the engine (thresholds, confidence: e.g. how well a 20-game profile predicts the full season) and later for Career mode | 2015-16 is the first season with every source (play types, hustle); a profile must stay current, but the engine's thresholds and confidence must be evidence-based | Ingest only the two MVP seasons; blend past seasons into current profiles |
| 9 | 2026-12-10 | Team analysis uses the **regular season only**. Ingestion takes the season type as a parameter so playoffs can be added later as a **separate** mode (e.g. players, or "how a team changes in the playoffs") | Playoffs: 16 teams, 4-28 games, single opponents; not a team's natural identity | Mixing playoffs into team profiles |
| 10 | 2026-12-10 | Volume stats are expressed **per 100 possessions**; shares and ratios are preferred when possible; **pace is measured once, explicitly**, in the Pace & Transition dimension. The warehouse stores raw **totals**, so the unit stays reversible | Per-minute/per-game volumes would leak pace into every dimension (counted six times) | Per 36 / per 48 minutes (kept as an option for future player analysis) |

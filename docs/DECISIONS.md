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
| 7 | 2026-12-10 | Code and docs in English, conversation in French *(proposed, awaiting validation)* | International portfolio | All French |

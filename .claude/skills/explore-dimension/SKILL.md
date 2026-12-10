---
name: explore-dimension
description: Analyse the candidate metrics of one NBA Identity Lab dimension (Offensive Identity, Defensive Identity, Team Structure...) and propose its style and performance scores for the product owner to validate. Use when the user types /explore-dimension <dimension> or asks to explore, analyse or define the metrics of a dimension.
argument-hint: <dimension name>
---

# Explore a dimension

Dimension to explore: **$ARGUMENTS**

Goal: give the product owner (a Data Analyst, who decides) the evidence to choose the metrics of
this dimension. Same procedure every time, so that every dimension is chosen with the same rigor.
Talk to the user in French; everything written in the repository stays in English.

## 1. Gather the constraints (read, do not skip)

- `config/methodology.yaml`: metrics already defined and dimensions already decided. **A metric
  scored in another dimension must not be scored again** (it would make dimensions correlate
  artificially); it may only appear as evidence.
- `docs/DECISIONS.md` and `docs/METHODOLOGY.md`: principles and earlier choices, including what was
  explicitly moved into this dimension (e.g. "isolation frequency is scored in Offensive Identity").
- `docs/DATA_DICTIONARY.md`: available tables and columns.
- `docs/ARCHITECTURE.md`, "Known data limitations": hustle starts in 2016-17; tracking misses
  1-3 games; tracking `min` is player-minutes.

## 2. List 5 to 10 candidates

For each: what it measures, its table and column, its unit, and whether you expect **style**
(what the team does: frequencies, shares, choices) or **performance** (how well: efficiency,
results). Watch for **style contaminated by performance**: a "style" metric that counts only made
shots (e.g. assisted field goals) also measures shooting.

Normalization rules (decision #10, #14):
- shares, rates and averages: as is;
- season totals: per 100 possessions, prorated to the games the table covers:
  `100.0 * t.x / (a.poss * t.gp / a.gp)` with `a = staging.team_advanced`;
  for hustle (no `gp`): `100.0 * h.x / (a.poss * h.min / a.min)`.

## 3. Compute the statistics with the bundled script

Write one SQL query in the scratchpad returning one row per team-season with the columns
`season`, `team` (from `staging.dim_team.team_abbreviation`), `net_rating`, then one column per
candidate (normalized, short snake_case names). Put the most characteristic style metric first:
the extremes are sorted by it. Check the query first with the `nba-warehouse` MCP `run_query` tool
(add `LIMIT 5`). Then run, from the project root:

```
uv run --no-sync python .claude/skills/explore-dimension/explore.py <path to the .sql file>
```

It prints within-season correlations, the link with net rating, year-to-year stability, flags
(duplicates |r| >= 0.75, unstable r < 0.35, performance-like |r| >= 0.30 with net rating) and the
extremes of the last complete and current seasons. Do not compute these numbers another way.

## 4. Propose

Present to the user, in French, concisely:

1. **What the data shows**: the candidates table (type, link with net rating, stability), the
   duplicates, and 2-3 lessons illustrated with named teams from the extremes.
2. **One methodological point** worth the analyst's judgement, if any (contamination, a choice
   versus execution, a heterogeneous dimension...).
3. **The proposal**: style metrics with relative weights, performance metrics with weights,
   evidence metrics, and anything to move to another dimension, each with its reason.
4. End with **one** question asking the user to validate the proposal.

Never write the YAML before the user validates.

## 5. After validation

- Add the metrics and the dimension to `config/methodology.yaml` (with `sign`, `per`, and a comment
  for each evidence metric saying why it is not scored).
- Add the dimension's section to `docs/METHODOLOGY.md` (table Role / Metric / Weight / Why, then
  "What the data showed").
- Add a decision row to `docs/DECISIONS.md` (decision, why, rejected alternatives).
- Run `uv run pytest` and `uv run ruff check .`: the methodology is validated on load.
- Do not commit or push: the user authorizes every commit.

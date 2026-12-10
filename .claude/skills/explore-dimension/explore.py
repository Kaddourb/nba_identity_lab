"""Statistics for candidate metrics of one dimension, always computed the same way.

Usage (from the project root):

    uv run --no-sync python .claude/skills/explore-dimension/explore.py candidates.sql

``candidates.sql`` holds one read-only query on the warehouse returning one row per team-season,
with columns ``season``, ``team``, ``net_rating`` and one column per candidate metric (already
normalized: per 100 possessions, shares...). The script prints, in Markdown:

1. within-season correlations between candidates (z-scores per season, last complete seasons);
2. each candidate's link with net rating and its year-to-year stability;
3. automatic flags: likely duplicates, unstable metrics, performance-like "style" metrics;
4. the extremes of the last complete season, and the current season's leaders.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from nba_identity_lab.seasons import current_season, parse_season
from nba_identity_lab.settings import Paths, find_project_root
from nba_identity_lab.warehouse.query import connect, to_markdown

FIRST_SEASON = "2016-17"  # first season with every source, hustle included
DUPLICATE_R = 0.75  # |r| above this: two candidates measure the same thing
UNSTABLE_R = 0.35  # year-to-year r below this: too noisy to define an identity
WINNING_R = 0.30  # |r| with net rating above this: behaves like performance


def md(frame: pd.DataFrame, index: bool = False) -> str:
    """Markdown table, reusing the warehouse formatter (no extra dependency)."""
    if index:
        frame = frame.reset_index().rename(columns={"index": ""})
    return to_markdown([str(c) for c in frame.columns], list(frame.itertuples(index=False)))


def zscores(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return df.groupby("season")[cols].transform(lambda s: (s - s.mean()) / s.std())


def year_to_year(df: pd.DataFrame, col: str) -> float:
    d = df[["team", "season", col]].copy()
    d["year"] = d["season"].map(parse_season)
    nxt = d.assign(year=d["year"] - 1)
    merged = d.merge(nxt, on=["team", "year"], suffixes=("", "_next"))
    return float(merged[col].corr(merged[f"{col}_next"]))


def main(sql_file: Path) -> None:
    root = find_project_root(Path(__file__).parent)
    with connect(Paths(root).warehouse) as con:
        df = con.execute(sql_file.read_text(encoding="utf-8")).fetchdf()

    missing = {"season", "team", "net_rating"} - set(df.columns)
    if missing:
        sys.exit(f"The query must return the columns {sorted(missing)}")
    metrics = [c for c in df.columns if c not in ("season", "team", "net_rating")]

    current = current_season()
    complete = df[(df["season"] >= FIRST_SEASON) & (df["season"] < current)].copy()
    last = complete["season"].max()
    z = zscores(complete, [*metrics, "net_rating"])

    print(f"## Within-season correlations ({FIRST_SEASON} to {last}, z-scores)\n")
    print(md(z[metrics].corr().round(2), index=True))

    print("\n## Link with winning and stability\n")
    rows = []
    for m in metrics:
        r_net = float(z[m].corr(z["net_rating"]))
        r_yoy = year_to_year(complete, m)
        rows.append(
            {"metric": m, "r_net_rating": round(r_net, 2), "r_next_season": round(r_yoy, 2)}
        )
    print(md(pd.DataFrame(rows)))

    print("\n## Flags\n")
    corr = z[metrics].corr()
    flags = [
        f"- Likely duplicates: `{a}` and `{b}` (r = {corr.loc[a, b]:.2f})"
        for i, a in enumerate(metrics)
        for b in metrics[i + 1 :]
        if abs(corr.loc[a, b]) >= DUPLICATE_R
    ]
    for row in rows:
        if row["r_next_season"] < UNSTABLE_R:
            flags.append(f"- Unstable: `{row['metric']}` (r = {row['r_next_season']} next season)")
        if abs(row["r_net_rating"]) >= WINNING_R:
            flags.append(
                f"- Behaves like performance: `{row['metric']}` "
                f"(r = {row['r_net_rating']} with net rating)"
            )
    print("\n".join(flags) or "- None")

    for season in (last, current):
        season_df = df[df["season"] == season]
        if season_df.empty:
            continue
        print(f"\n## Extremes {season} (sorted by `{metrics[0]}`)\n")
        ranked = season_df.sort_values(metrics[0], ascending=False)
        shown = pd.concat([ranked.head(4), ranked.tail(4)])
        print(md(shown[["team", *metrics, "net_rating"]].round(3)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))

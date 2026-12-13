"""Data of the Streamlit app: reads the exported Parquet tables and shapes one team page.

Pure functions, no Streamlit: ``team_page`` returns the JSON-ready dictionary the page template
renders, so it can be tested without a browser.
"""

from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image

from nba_identity_lab.methodology import Methodology

LOGO_DIR = Path(__file__).parents[3] / "team_logos"
TABLES = ("teams", "cards", "card_stats", "badges", "style_dna", "verdicts", "rating_weights")

# Display only: card pictograms (48 x 48 line icons) and one-line explanations.
CARD_ICONS = {
    "pace_transition": "M23 24 a9 9 0 1 0 18 0 a9 9 0 1 0 -18 0 M6 17 H18 M4 24 H19 M8 31 H18",
    "passing": (
        "M6 36 a4 4 0 1 0 8 0 a4 4 0 1 0 -8 0 M20 10 a4 4 0 1 0 8 0 a4 4 0 1 0 -8 0 "
        "M34 36 a4 4 0 1 0 8 0 a4 4 0 1 0 -8 0 M12 32 L21 15 M27 15 L36 32 M33 37 H15"
    ),
    "physicality": "M5 24 H43 M10 15 V33 M16 18 V30 M32 18 V30 M38 15 V33",
    "offense": "M9 6 H39 V20 H9 Z M18 13 H30 M15 25 H33 M17 25 L20 40 M24 25 V40 M31 25 L28 40 "
    "M18 33 H30",
    "defense": "M24 5 L40 11 V23 C40 33 33 40 24 43 C15 40 8 33 8 23 V11 Z M17 23 L22 28 L31 18",
    "roster": (
        "M11 17 a6 6 0 1 0 12 0 a6 6 0 1 0 -12 0 M26 17 a6 6 0 1 0 12 0 a6 6 0 1 0 -12 0 "
        "M5 41 C5 31 29 31 29 41 M20 41 C20 31 44 31 44 41"
    ),
}
CARD_ABOUT = {
    "pace_transition": "How much and how well the team runs.",
    "passing": "Does the ball move, and does moving it create baskets?",
    "physicality": "Who wins the glass and the contact game.",
    "offense": "How efficiently the team scores.",
    "defense": "How hard the team is to score on.",
    "roster": "Roster context, not a rating: each number is a percentile within the league "
    "(100 = most).",
}

# Team colours (header background, monogram circle). Colours only: no logos (trademarks).
TEAM_COLORS = {
    "ATL": ("#C8102E", "#FDB927"),
    "BOS": ("#007A33", "#BA9653"),
    "BKN": ("#1A1A1A", "#FFFFFF"),
    "CHA": ("#1D1160", "#00A3B4"),
    "CHI": ("#CE1141", "#FFFFFF"),
    "CLE": ("#860038", "#FDBB30"),
    "DAL": ("#00538C", "#B8C4CA"),
    "DEN": ("#0E2240", "#FEC524"),
    "DET": ("#1D42BA", "#E0E3E8"),
    "GSW": ("#1D428A", "#FFC72C"),
    "HOU": ("#CE1141", "#E0E3E8"),
    "IND": ("#002D62", "#FDBB30"),
    "LAC": ("#1D428A", "#E0E3E8"),
    "LAL": ("#552583", "#FDB927"),
    "MEM": ("#12173F", "#7D9BC1"),
    "MIA": ("#98002E", "#F9A01B"),
    "MIL": ("#00471B", "#EEE1C6"),
    "MIN": ("#0C2340", "#78BE20"),
    "NOP": ("#0C2340", "#C8A14B"),
    "NYK": ("#006BB6", "#F58426"),
    "OKC": ("#007AC1", "#EF3B24"),
    "ORL": ("#0077C0", "#C4CED4"),
    "PHI": ("#006BB6", "#E0E3E8"),
    "PHX": ("#1D1160", "#E56020"),
    "POR": ("#1A1A1A", "#E03A3E"),
    "SAC": ("#5A2D81", "#C4CED4"),
    "SAS": ("#1E2329", "#C4CED4"),
    "TOR": ("#CE1141", "#E0E3E8"),
    "UTA": ("#002B5C", "#F9A01B"),
    "WAS": ("#002B5C", "#E31837"),
}
DEFAULT_COLORS = ("#1E2329", "#C4CED4")

# Team emblems (original designs in team_logos/, scripts/make_team_logos.py): file per team.
LOGO_FILES = {
    "ATL": "hawks", "BOS": "celtics", "BKN": "nets", "CHA": "hornets", "CHI": "bulls",
    "CLE": "cavaliers", "DAL": "mavericks", "DEN": "nuggets", "DET": "pistons",
    "GSW": "warriors", "HOU": "rockets", "IND": "pacers", "LAC": "clippers", "LAL": "lakers",
    "MEM": "grizzlies", "MIA": "heat", "MIL": "bucks", "MIN": "timberwolves", "NOP": "pelicans",
    "NYK": "knicks", "OKC": "thunder", "ORL": "magic", "PHI": "76ers", "PHX": "suns",
    "POR": "trailBlazers", "SAC": "kings", "SAS": "spurs", "TOR": "raptors", "UTA": "jazz",
    "WAS": "wizards",
}  # fmt: skip
LOGO_PIXELS = 160  # embedded size: sharp at 2x for the 68-80 px emblems, ~10 KB each


def logo(abbreviation: str, pixels: int = LOGO_PIXELS, directory: Path = LOGO_DIR) -> str | None:
    """The team emblem as a PNG data URI (pages are embedded HTML: no file URLs), or None.

    The cache key includes the file's modification time: a replaced logo file is picked up by
    a running app without a restart."""
    stem = LOGO_FILES.get(abbreviation)
    path = directory / f"{stem}.png" if stem else None
    if path is None or not path.is_file():
        return None
    return _encode(str(path), path.stat().st_mtime_ns, pixels)


@lru_cache(maxsize=128)
def _encode(path: str, modified: int, pixels: int) -> str:
    """Fit the image in a ``pixels`` square, keeping its proportions (logos are not all square)."""
    image = Image.open(path).convert("RGBA")
    image.thumbnail((pixels, pixels), Image.LANCZOS)
    square = Image.new("RGBA", (pixels, pixels), (0, 0, 0, 0))
    square.paste(image, ((pixels - image.width) // 2, (pixels - image.height) // 2))
    buffer = io.BytesIO()
    square.save(buffer, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def load_tables(directory: Path) -> dict[str, pd.DataFrame]:
    return {name: pd.read_parquet(directory / f"{name}.parquet") for name in TABLES}


def _ordinal(n: int) -> str:
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _number(value: Any) -> int | None:
    return None if value is None or pd.isna(value) else int(value)


def _rows(frame: pd.DataFrame, season: str, team_id: int) -> pd.DataFrame:
    return frame[(frame["season"] == season) & (frame["team_id"] == team_id)]


def _archetype(team: pd.Series, side: str, family: str) -> dict[str, Any]:
    """Archetype chip: name, description, match with the profile and the runner-up."""
    match = team.get(f"{side}_match")
    detail = team.get(f"{side}_description") or ""
    if match is not None and pd.notna(match):
        detail += f" Match {round(match)}% with the profile"
        runner = team.get(f"{side}_runner_up")
        detail += f"; next closest: {runner}." if runner else "."
    return {"family": family, "name": team[f"{side}_archetype"], "detail": detail.strip()}


def team_page(tables: dict[str, pd.DataFrame], season: str, team_id: int) -> dict[str, Any]:
    """Everything the team page shows for one team-season, as plain JSON types."""
    team = _rows(tables["teams"], season, team_id).iloc[0]
    header, circle = TEAM_COLORS.get(team["abbreviation"], DEFAULT_COLORS)
    badges = _rows(tables["badges"], season, team_id)
    stats = _rows(tables["card_stats"], season, team_id)

    cards = []
    for card in _rows(tables["cards"], season, team_id).itertuples():
        own = stats[stats["card"] == card.card].sort_values("position")
        own_badges = badges[badges["card"] == card.card]
        about = CARD_ABOUT.get(card.card, "")
        if card.rated:
            about += f" Rating from the stats that drive {card.target[0].lower()}"
            about += f"{card.target[1:]}; 60 = league average."
        cards.append(
            {
                "key": card.card,
                "name": card.label,
                "rating": _number(card.rating),
                "rank": _number(card.rank),
                "tier": card.tier,
                "icon": CARD_ICONS.get(card.card, ""),
                "about": about,
                "chips": [
                    {"name": b.badge, "desc": b.description} for b in own_badges.itertuples()
                ],
                "stats": [
                    {
                        "code": s.code,
                        "value": _number(s.display),
                        "label": s.label,
                        "text": s.value_text,
                        "weight": None if pd.isna(s.weight) else round(100 * s.weight),
                        "low": s.confidence == "low",
                    }
                    for s in own.itertuples()
                ],
            }
        )

    dna = _rows(tables["style_dna"], season, team_id).sort_values("position")
    verdicts = _rows(tables["verdicts"], season, team_id)

    def verdict(side: str) -> list[dict[str, Any]]:
        rows = verdicts[verdicts["side"] == side].sort_values("rank", ascending=side == "good")
        return [
            {
                "name": v.label,
                "value": v.value_text,
                "rank": int(v.rank),
                "width": round(100 * (v.n_teams - v.rank) / (v.n_teams - 1)),
                "low": v.confidence == "low",
            }
            for v in rows.itertuples()
        ]

    return {
        "team": {
            "abbreviation": team["abbreviation"],
            "name": team["name"],
            "season": season,
            "games": int(team["gp"]),
            "record": f"{int(team['w'])}–{int(team['l'])}",
            "net": f"{team['net_rating']:+.1f}",
            "overall": _number(team["overall"]),
            "overall_rank": _number(team["overall_rank"]),
            "date": pd.Timestamp(team["snapshot_date"]).strftime("%b %d, %Y"),
            "header": header,
            "circle": circle,
            "logo": logo(team["abbreviation"]),
            "archetypes": [
                _archetype(team, "offensive", "Offense"),
                _archetype(team, "defensive", "Defense"),
            ],
        },
        "cards": cards,
        "dna": [
            {"code": d.code, "value": round(d.percentile), "label": d.label}
            for d in dna.itertuples()
            if pd.notna(d.percentile)
        ],
        "badges": [
            {
                "name": b.badge,
                "value": round(b.percentile),
                "ordinal": _ordinal(round(b.percentile)),
                "kind": b.kind,
                "side": b.side,
                "family": b.family_label,
                "card": b.card if b.kind != "style" else "dna",
                "desc": b.description,
                "provisional": bool(b.provisional),
            }
            for b in badges.itertuples()
        ],
        "verdicts": {"good": verdict("good"), "bad": verdict("bad")},
    }


# Short column codes of the rated cards on the League page, in card order.
CARD_CODES = {
    "pace_transition": "PAC",
    "passing": "PAS",
    "physicality": "PHY",
    "offense": "OFF",
    "defense": "DEF",
}


def league_page(tables: dict[str, pd.DataFrame], season: str) -> dict[str, Any]:
    """Every team of a season: record, archetypes, card ratings and badge counts."""
    teams = tables["teams"][tables["teams"]["season"] == season]
    cards = tables["cards"][(tables["cards"]["season"] == season) & tables["cards"]["rated"]]
    badges = tables["badges"][
        (tables["badges"]["season"] == season) & (tables["badges"]["kind"] == "performance")
    ]
    columns = cards[["card", "label", "position"]].drop_duplicates("card").sort_values("position")
    ratings = cards.set_index(["team_id", "card"])["rating"]
    rows = []
    for team in teams.itertuples():
        own = badges[badges["team_id"] == team.team_id]
        header, circle = TEAM_COLORS.get(team.abbreviation, DEFAULT_COLORS)
        rows.append(
            {
                "abbr": team.abbreviation,
                "name": team.name,
                "w": int(team.w),
                "l": int(team.l),
                "net": round(float(team.net_rating), 1),
                "overall": _number(team.overall),
                "off": team.offensive_archetype or "Balanced",
                "def": team.defensive_archetype or "Balanced",
                "ratings": {c: _number(ratings.get((team.team_id, c))) for c in columns["card"]},
                "up": int((own["side"] == "high").sum()),
                "down": int((own["side"] == "low").sum()),
                "header": header,
                "circle": circle,
                "logo": logo(team.abbreviation, pixels=64),  # 30 rows: keep the page light
            }
        )
    date = pd.Timestamp(teams["snapshot_date"].max()).strftime("%b %d, %Y")
    return {
        "season": season,
        "date": date,
        "columns": [
            {"key": c.card, "code": CARD_CODES.get(c.card, c.card[:3].upper()), "label": c.label}
            for c in columns.itertuples()
        ],
        "rows": rows,
    }


EDGE_MIN_GAP = 6  # half a standard deviation on the card scale (12 = one)
EDGE_COUNT = 6


def matchup_edges(first: dict[str, Any], second: dict[str, Any]) -> dict[str, list]:
    """The biggest stat-rating gaps between two team pages, each stat once (a stat can sit on
    two cards): where each team has the edge, largest first."""
    other = {c["key"]: c for c in second["cards"]}
    seen, gaps = set(), []
    for card in first["cards"]:
        if card["rating"] is None or card["key"] not in other:
            continue
        for mine, theirs in zip(card["stats"], other[card["key"]]["stats"], strict=True):
            if mine["label"] in seen or mine["value"] is None or theirs["value"] is None:
                continue
            seen.add(mine["label"])
            gaps.append((mine["value"] - theirs["value"], card["name"], mine, theirs))

    def side(sign: int) -> list[dict[str, Any]]:
        picked = sorted(
            (g for g in gaps if sign * g[0] >= EDGE_MIN_GAP), key=lambda g: -sign * g[0]
        )
        return [
            {
                "label": mine["label"],
                "card": name,
                "gap": abs(gap),
                "own": (mine if sign > 0 else theirs)["text"],
                "other": (theirs if sign > 0 else mine)["text"],
            }
            for gap, name, mine, theirs in picked[:EDGE_COUNT]
        ]

    return {"first": side(1), "second": side(-1)}


def compare_page(
    tables: dict[str, pd.DataFrame], season: str, first_id: int, second_id: int
) -> dict[str, Any]:
    """Two team pages of the same season and their matchup edges."""
    first = team_page(tables, season, first_id)
    second = team_page(tables, season, second_id)
    return {
        "season": season,
        "first": first,
        "second": second,
        "edges": matchup_edges(first, second),
    }


# Short codes of the style axes (same as the Style DNA radar).
AXIS_CODES = {
    "pace_transition.style": "TMP",
    "ball_movement.style": "BAL",
    "physicality_rebounding.style": "PHY",
    "offensive_identity.three_point_volume": "3PT",
    "offensive_identity.rim_pressure": "RIM",
    "offensive_identity.shot_creation": "ISO",
    "defensive_identity.shot_profile_allowed": "PNT",
    "defensive_identity.pressure": "PRS",
}


def methodology_page(
    methodology: Methodology, tables: dict[str, pd.DataFrame], season: str
) -> dict[str, Any]:
    """Everything the Methodology page shows, read from the configuration (and, for the overall
    rating weights and archetype shares, from the exported data): it always matches the engine."""
    labels = {name: m.label for name, m in methodology.metrics.items()}
    dimensions = []
    for dim in methodology.dimensions.values():
        if dim.is_context:
            dimensions.append(
                {
                    "name": dim.label,
                    "question": dim.question,
                    "context": [labels[m] for m in dim.indicators or []],
                    "style": [],
                    "quality": [],
                }
            )
        else:
            style = [labels[m] for weights in dim.style_scores().values() for m in weights]
            dimensions.append(
                {
                    "name": dim.label,
                    "question": dim.question,
                    "context": [],
                    "style": style,
                    "quality": [labels[m] for m in dim.performance or {}],
                }
            )

    cards = []
    if methodology.cards is not None:
        for card in methodology.cards.items.values():
            weights = card.weights() if card.rated else {}
            cards.append(
                {
                    "name": card.label,
                    "target": card.target,
                    "fit": card.fit,
                    "stats": [
                        {
                            "code": s.code,
                            "label": s.label or labels[s.metric],
                            "weight": round(100 * weights[i]) if card.rated else None,
                        }
                        for i, s in enumerate(card.stats)
                    ],
                }
            )

    weights = tables["rating_weights"]
    own = weights[(weights["season"] == season) & (weights["weight"] >= 0.01)]
    teams = tables["teams"]

    def shares(column: str) -> dict[str, int]:
        counts = teams[column].fillna("Balanced").value_counts(normalize=True)
        return {name: round(100 * share) for name, share in counts.items()}

    archetypes = {}
    for family_name, family in methodology.archetypes.items():
        share = shares(f"{family_name}_archetype")
        archetypes[family_name] = {
            "axes": [AXIS_CODES.get(a, a) for a in family.axes],
            "band": list(family.neutral_band),
            "balanced": share.get(family.fallback, 0),
            "profiles": [
                {
                    "name": p.name,
                    "description": p.description,
                    "share": share.get(p.name, 0),
                    "targets": {AXIS_CODES.get(a, a): v for a, v in p.targets.items()},
                }
                for p in family.profiles
            ],
        }

    return {
        "season": season,
        "dimensions": dimensions,
        "cards": cards,
        "rating": {
            "trained_on": own["trained_on"].iloc[0].split(",") if len(own) else [],
            "weights": [
                {"label": w.label, "weight": round(100 * w.weight)}
                for w in own.sort_values("weight", ascending=False).itertuples()
            ],
        },
        "archetypes": archetypes,
        "badges": [
            {
                "family": b.label,
                "kind": b.kind,
                "high": b.high_threshold,
                "low": b.low_threshold,
                "items": [[i.high, i.low] for i in b.items],
            }
            for b in methodology.badges.values()
        ],
        "confidence": (
            {"high": methodology.confidence.high, "medium": methodology.confidence.medium}
            if methodology.confidence
            else None
        ),
    }

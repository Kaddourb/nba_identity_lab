"""NBA season labels such as ``"2025-26"``."""

from __future__ import annotations

import re
from datetime import date

_SEASON_RE = re.compile(r"^(\d{4})-(\d{2})$")

# The regular season starts in October: from October on, the new season is "current".
SEASON_START_MONTH = 10


def parse_season(label: str) -> int:
    """Return the starting year of a season label, e.g. ``"2025-26"`` -> 2025."""
    match = _SEASON_RE.match(label)
    if not match:
        raise ValueError(f"Invalid season label {label!r}, expected e.g. '2025-26'")
    start, end = int(match.group(1)), int(match.group(2))
    if (start + 1) % 100 != end:
        raise ValueError(f"Invalid season label {label!r}: years are not consecutive")
    return start


def season_label(start_year: int) -> str:
    """Return the label of the season starting in ``start_year``, e.g. 2025 -> ``"2025-26"``."""
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def current_season(today: date | None = None) -> str:
    today = today or date.today()
    start = today.year if today.month >= SEASON_START_MONTH else today.year - 1
    return season_label(start)


def season_range(first: str, last: str) -> list[str]:
    """All season labels from ``first`` to ``last``, both included."""
    start, end = parse_season(first), parse_season(last)
    if start > end:
        raise ValueError(f"First season {first} is after last season {last}")
    return [season_label(year) for year in range(start, end + 1)]

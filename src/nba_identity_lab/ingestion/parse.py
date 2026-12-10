"""Turn raw stats.nba.com JSON responses into tables."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd


def result_sets(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Endpoints return either ``resultSets`` (list or dict) or ``resultSet``."""
    sets = response.get("resultSets", response.get("resultSet"))
    if sets is None:
        raise ValueError("Response has no resultSets/resultSet")
    return sets if isinstance(sets, list) else [sets]


def slugify(label: str) -> str:
    """``"In The Paint (Non-RA)"`` -> ``"in_the_paint_non_ra"``."""
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def flatten_headers(headers: list[Any]) -> list[str]:
    """Return one flat, unique column name per value.

    Most endpoints use a plain list of names. Shot-location endpoints use two header rows:
    groups (court zones) spanning several columns, then the column names repeated per zone.
    Those become ``<zone>_<column>``, e.g. ``restricted_area_FGA``.
    """
    if not headers or isinstance(headers[0], str):
        return _dedupe([str(name) for name in headers])

    groups, columns = headers[0], headers[1]
    names: list[str] = list(columns["columnNames"])
    skip = int(groups.get("columnsToSkip", 0))
    span = int(groups["columnSpan"])
    flat = names[:skip]
    for index, group in enumerate(groups["columnNames"]):
        start = skip + index * span
        flat.extend(f"{slugify(group)}_{name}" for name in names[start : start + span])
    return _dedupe(flat)


def _dedupe(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for name in names:
        count = seen.get(name, 0)
        out.append(name if count == 0 else f"{name}_{count + 1}")
        seen[name] = count + 1
    return out


def to_frame(response: dict[str, Any], index: int = 0) -> pd.DataFrame:
    """The ``index``-th result set of a response as a DataFrame."""
    result_set = result_sets(response)[index]
    columns = flatten_headers(result_set["headers"])
    rows = result_set["rowSet"]
    if rows and len(rows[0]) != len(columns):
        raise ValueError(f"{len(columns)} headers but {len(rows[0])} values per row")
    return pd.DataFrame(rows, columns=columns)

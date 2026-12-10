"""Load and validate ``config/methodology.yaml``.

The methodology is data, not code: this module only checks that it is complete and consistent,
so a typo or a contradiction fails loudly instead of silently producing wrong identities.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from nba_identity_lab.ingestion.catalog import CATALOG_BY_NAME
from nba_identity_lab.warehouse.derived import DERIVED_TABLE, STRUCTURE_TABLE

KNOWN_TABLES = frozenset(CATALOG_BY_NAME) | {DERIVED_TABLE, STRUCTURE_TABLE}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _check_weights(owner: str, weights: dict[str, float]) -> None:
    if not weights:
        raise ValueError(f"{owner}: no metric")
    if any(w <= 0 for w in weights.values()):
        raise ValueError(f"{owner}: weights must be positive")


def _normalize(weights: dict[str, float]) -> dict[str, float]:
    """Weights are relative in the YAML; the engine uses them scaled to sum to 1."""
    total = sum(weights.values())
    return {metric: weight / total for metric, weight in weights.items()}


class Source(_Strict):
    """Where a metric comes from.

    ``per``: ``value`` uses the column as is (rates, shares, averages);
    ``100_possessions`` divides a season total by the team's possessions over the games covered by
    *that table*: possessions x (table gp / team gp), or x (table min / team min) for tables
    without games played (hustle). Player tracking misses a few games, so a tracking total must
    not be divided by the possessions of all games (decisions #10 and #14).
    """

    table: str
    column: str
    where: dict[str, str] = Field(default_factory=dict)
    per: Literal["value", "100_possessions"] = "value"

    @model_validator(mode="after")
    def _known_table(self) -> Source:
        if self.table not in KNOWN_TABLES:
            raise ValueError(f"unknown staging table {self.table!r}")
        return self


Kind = Literal["style", "performance", "context"]


class Metric(_Strict):
    """``context`` metrics describe a team's situation (e.g. its roster), not how it plays:
    they are shown, never part of a style or performance score, never used by archetypes."""

    label: str
    description: str
    kind: Kind
    sign: Literal[1, -1]
    source: Source


class Facet(_Strict):
    """One style axis of a dimension whose traits point in different directions (decision #16)."""

    label: str
    description: str
    metrics: dict[str, float]


class Dimension(_Strict):
    """Two shapes (decision #19):

    * an **identity** dimension: one ``style`` score or several style ``facets`` (never both),
      plus a ``performance`` score;
    * a **context** dimension: only ``indicators`` (context metrics shown one by one), no score
      and no role in archetypes.
    """

    label: str
    question: str
    style: dict[str, float] | None = None
    facets: dict[str, Facet] | None = None
    performance: dict[str, float] | None = None
    indicators: list[str] | None = None
    evidence: list[str] = Field(default_factory=list)

    @property
    def is_context(self) -> bool:
        return self.indicators is not None

    @model_validator(mode="after")
    def _shape(self) -> Dimension:
        if self.is_context:
            if self.style is not None or self.facets is not None or self.performance is not None:
                raise ValueError(f"{self.label}: a context dimension has only `indicators`")
            if not self.indicators:
                raise ValueError(f"{self.label}: no indicator")
            return self
        if (self.style is None) == (self.facets is None):
            raise ValueError(f"{self.label}: give either `style` or `facets`, not both or neither")
        if self.performance is None:
            raise ValueError(f"{self.label}: an identity dimension needs a `performance` score")
        for name, weights in self.style_scores_raw().items():
            _check_weights(f"{self.label} / {name}", weights)
        _check_weights(f"{self.label} / performance", self.performance)
        return self

    def style_scores_raw(self) -> dict[str, dict[str, float]]:
        if self.style is not None:
            return {"style": self.style}
        return {name: facet.metrics for name, facet in (self.facets or {}).items()}

    def style_scores(self) -> dict[str, dict[str, float]]:
        """Each style score (``style``, or one per facet) with weights summing to 1."""
        return {name: _normalize(w) for name, w in self.style_scores_raw().items()}

    def normalized(self, part: Literal["style", "performance"]) -> dict[str, float]:
        if part == "performance":
            if self.performance is None:
                raise ValueError(f"{self.label} is a context dimension: no performance score")
            return _normalize(self.performance)
        if self.style is None:
            raise ValueError(f"{self.label} has no single style score: use style_scores()")
        return _normalize(self.style)

    def scored_metrics(self) -> dict[str, Kind]:
        """Every metric the dimension uses with its role; each may appear only once.

        Context indicators are listed with the role ``context``.
        """
        scored: dict[str, Kind] = {}
        parts: list[tuple[Kind, dict[str, float]]] = [
            *(("style", w) for w in self.style_scores_raw().values()),
            ("performance", self.performance or {}),
            ("context", dict.fromkeys(self.indicators or [], 1.0)),
        ]
        for part, weights in parts:
            for metric in weights:
                if metric in scored:
                    raise ValueError(f"{self.label}: {metric!r} is scored twice")
                scored[metric] = part
        return scored


class Normalization(_Strict):
    scope: Literal["season"]
    score: Literal["zscore"]
    display: Literal["percentile"]


class Methodology(_Strict):
    version: int
    normalization: Normalization
    metrics: dict[str, Metric]
    dimensions: dict[str, Dimension]

    @model_validator(mode="after")
    def _consistent(self) -> Methodology:
        scored_in: dict[str, str] = {}
        for name, dim in self.dimensions.items():
            for metric, part in dim.scored_metrics().items():
                if metric not in self.metrics:
                    raise ValueError(f"{name}: unknown metric {metric!r}")
                if self.metrics[metric].kind != part:
                    # Style and performance never mix (CLAUDE.md, decision #2).
                    raise ValueError(
                        f"{name}: {metric!r} is a {self.metrics[metric].kind} metric "
                        f"used in a {part} score"
                    )
                if metric in scored_in:
                    # Scoring a metric twice would make two dimensions correlate artificially.
                    raise ValueError(
                        f"{metric!r} is scored in both {scored_in[metric]!r} and {name!r}"
                    )
                scored_in[metric] = name
            for metric in dim.evidence:
                if metric not in self.metrics:
                    raise ValueError(f"{name}: unknown evidence metric {metric!r}")
                if metric in dim.scored_metrics():
                    raise ValueError(f"{name}: {metric!r} is both scored and evidence")
        return self


def load_methodology(path: Path) -> Methodology:
    with path.open(encoding="utf-8") as handle:
        return Methodology.model_validate(yaml.safe_load(handle))

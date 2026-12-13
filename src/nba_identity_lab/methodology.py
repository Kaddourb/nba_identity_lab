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


class ArchetypeProfile(_Strict):
    """Target percentiles (0-100) on the style axes that define an archetype."""

    name: str
    description: str
    targets: dict[str, float] = Field(min_length=1)

    @model_validator(mode="after")
    def _bounded(self) -> ArchetypeProfile:
        if any(not 0 <= v <= 100 for v in self.targets.values()):
            raise ValueError(f"{self.name}: targets are percentiles, 0-100")
        return self


class ArchetypeFamily(_Strict):
    """Closest profile wins (decision #30); the fallback when every axis is inside the band."""

    label: str
    fallback: str
    neutral_band: tuple[float, float]
    axes: list[str] = Field(min_length=1)
    profiles: list[ArchetypeProfile] = Field(min_length=1)

    @model_validator(mode="after")
    def _shape(self) -> ArchetypeFamily:
        low, high = self.neutral_band
        if not 0 <= low < 50 < high <= 100:
            raise ValueError(f"{self.label}: `neutral_band` must surround 50")
        for profile in self.profiles:
            outside = set(profile.targets) - set(self.axes)
            if outside:
                raise ValueError(f"{profile.name}: targets {sorted(outside)} are not family axes")
        return self


class BadgeItem(_Strict):
    score: str
    high: str
    low: str


class BadgeFamily(_Strict):
    """A badge when a score's percentile is >= ``high_threshold`` or <= ``low_threshold``."""

    label: str
    kind: Kind
    high_threshold: float = Field(ge=50, le=100)
    low_threshold: float = Field(ge=0, le=50)
    items: list[BadgeItem]


class Confidence(_Strict):
    """Confidence levels from the reliability curves (decision #25).

    ``r`` is the correlation, over past seasons, between a score after N games and at season
    end: >= ``high`` is high, >= ``medium`` is medium, below is low. Labels resting on a
    low-confidence score are marked provisional.
    """

    high: float = Field(gt=0, le=1)
    medium: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def _ordered(self) -> Confidence:
        if self.medium >= self.high:
            raise ValueError("confidence: `medium` must be below `high`")
        return self

    def level(self, r: float) -> str:
        if r >= self.high:
            return "high"
        return "medium" if r >= self.medium else "low"


class CardStat(_Strict):
    metric: str
    code: str = Field(min_length=2, max_length=3)
    label: str | None = None  # card wording when it differs from the metric's label
    direction: Literal[1, -1] = 1
    weight: float | None = Field(default=None, gt=0)


class Card(_Strict):
    """A team-page card (decision #27). Rated when every stat has a weight (estimated against
    ``target``); a context card has no weights and no target, and shows percentiles."""

    dimension: str  # the card shows the badges of this dimension
    label: str
    target: str | None = None
    fit: float | None = Field(default=None, ge=0, le=1)  # R² of the weight model
    stats: list[CardStat] = Field(min_length=1)

    @property
    def rated(self) -> bool:
        return self.target is not None

    def weights(self) -> dict[int, float]:
        """Normalized weight of each stat, by position (a metric may appear on two cards)."""
        total = sum(s.weight or 0.0 for s in self.stats)
        return {i: (s.weight or 0.0) / total for i, s in enumerate(self.stats)}

    @model_validator(mode="after")
    def _shape(self) -> Card:
        weighted = [s.weight is not None for s in self.stats]
        if self.rated and not all(weighted):
            raise ValueError(f"card {self.label!r}: a rated card needs a weight on every stat")
        if not self.rated and any(weighted):
            raise ValueError(f"card {self.label!r}: a context card has no weights")
        return self


class Tiers(_Strict):
    gold: float
    silver: float


class Cards(_Strict):
    center: float
    spread: float = Field(gt=0)
    min_weight: float = Field(ge=0, lt=1)
    tiers: Tiers
    items: dict[str, Card]

    def rating(self, z: float) -> int:
        """Rating on the card scale, bounded to [1, 99]."""
        return int(max(1, min(99, round(self.center + self.spread * z))))

    def tier(self, rating: int) -> str:
        if rating >= self.tiers.gold:
            return "gold"
        return "silver" if rating >= self.tiers.silver else "bronze"


class TeamRating(_Strict):
    """Overall team rating (decision #29): stat weights learned on the previous seasons' win%."""

    window: int = Field(ge=1)
    ridge: float = Field(ge=0)
    center: float
    spread: float = Field(gt=0)
    reference: tuple[str, str]

    def rating(self, z: float) -> int:
        return int(max(1, min(99, round(self.center + self.spread * z))))


class Methodology(_Strict):
    version: int
    normalization: Normalization
    metrics: dict[str, Metric]
    dimensions: dict[str, Dimension]
    archetypes: dict[str, ArchetypeFamily] = Field(default_factory=dict)
    badges: dict[str, BadgeFamily] = Field(default_factory=dict)
    confidence: Confidence | None = None
    cards: Cards | None = None
    team_rating: TeamRating | None = None

    def score_kinds(self) -> dict[str, Kind]:
        """Every score id ``<dimension>.<score>`` with its kind."""
        kinds: dict[str, Kind] = {}
        for name, dim in self.dimensions.items():
            if dim.is_context:
                kinds.update({f"{name}.{m}": "context" for m in dim.indicators or []})
            else:
                kinds.update({f"{name}.{s}": "style" for s in dim.style_scores()})
                kinds[f"{name}.performance"] = "performance"
        return kinds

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
        self._check_labels()
        self._check_cards()
        return self

    def _check_cards(self) -> None:
        if self.cards is None:
            return
        for name, card in self.cards.items.items():
            if card.dimension not in self.dimensions:
                raise ValueError(f"card {name}: unknown dimension {card.dimension!r}")
            for stat in card.stats:
                if stat.metric not in self.metrics:
                    raise ValueError(f"card {name}: unknown metric {stat.metric!r}")
                is_context = self.metrics[stat.metric].kind == "context"
                if card.rated == is_context:
                    # A rating never rests on roster context, a context card shows context only.
                    raise ValueError(
                        f"card {name}: {stat.metric!r} is {self.metrics[stat.metric].kind}, "
                        f"the card is {'rated' if card.rated else 'context'}"
                    )
            if card.rated:
                low = [
                    s.metric
                    for i, s in enumerate(card.stats)
                    if card.weights()[i] < self.cards.min_weight
                ]
                if low:
                    raise ValueError(f"card {name}: weights under min_weight for {low}")

    def _check_labels(self) -> None:
        kinds = self.score_kinds()
        for family_name, family in self.archetypes.items():
            for axis in family.axes:
                if axis not in kinds:
                    raise ValueError(f"{family_name}: unknown score {axis!r}")
                if kinds[axis] != "style":
                    # Archetypes describe how a team plays, never how well (CLAUDE.md).
                    raise ValueError(
                        f"{family_name}: archetypes use style only, {axis!r} is {kinds[axis]}"
                    )
        for family_name, badges in self.badges.items():
            for item in badges.items:
                if item.score not in kinds:
                    raise ValueError(f"{family_name}: unknown score {item.score!r}")
                if kinds[item.score] != badges.kind:
                    raise ValueError(
                        f"{family_name}: {item.score!r} is {kinds[item.score]}, "
                        f"the family is {badges.kind}"
                    )


def load_methodology(path: Path) -> Methodology:
    with path.open(encoding="utf-8") as handle:
        return Methodology.model_validate(yaml.safe_load(handle))

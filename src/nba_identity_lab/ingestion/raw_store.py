"""Raw snapshot storage: one JSON file per request and per day, never modified afterwards.

Layout::

    data/raw/<season_type>/<season>/<dataset>/<variant>/<YYYY-MM-DD>.json
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


def season_type_slug(season_type: str) -> str:
    return season_type.lower().replace(" ", "_")


@dataclass(frozen=True)
class Snapshot:
    season: str
    dataset: str
    variant: str
    snapshot_date: date
    path: Path


class RawStore:
    def __init__(self, root: Path, season_type: str) -> None:
        self.root = root / season_type_slug(season_type)
        self.season_type = season_type

    def folder(self, season: str, dataset: str, variant: str) -> Path:
        return self.root / season / dataset / variant

    def snapshot_dates(self, season: str, dataset: str, variant: str) -> list[date]:
        folder = self.folder(season, dataset, variant)
        if not folder.is_dir():
            return []
        return sorted(date.fromisoformat(path.stem) for path in folder.glob("*.json"))

    def save(
        self,
        season: str,
        dataset: str,
        variant: str,
        snapshot_date: date,
        response: dict[str, Any],
        meta: dict[str, Any],
    ) -> Path:
        path = self.folder(season, dataset, variant) / f"{snapshot_date.isoformat()}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"meta": meta, "response": response}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        tmp.replace(path)  # atomic: a crash never leaves a half-written snapshot
        return path

    def seasons(self) -> list[str]:
        if not self.root.is_dir():
            return []
        return sorted(path.name for path in self.root.iterdir() if path.is_dir())

    def latest_snapshots(self, dataset: str) -> list[Snapshot]:
        """The most recent snapshot of every (season, variant) of ``dataset``."""
        result: list[Snapshot] = []
        for season in self.seasons():
            dataset_dir = self.root / season / dataset
            if not dataset_dir.is_dir():
                continue
            for variant_dir in sorted(p for p in dataset_dir.iterdir() if p.is_dir()):
                dates = self.snapshot_dates(season, dataset, variant_dir.name)
                if dates:
                    latest = dates[-1]
                    result.append(
                        Snapshot(
                            season=season,
                            dataset=dataset,
                            variant=variant_dir.name,
                            snapshot_date=latest,
                            path=variant_dir / f"{latest.isoformat()}.json",
                        )
                    )
        return result

    @staticmethod
    def load(path: Path) -> dict[str, Any]:
        payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return payload

"""Project paths and pipeline settings loaded from ``config/pipeline.yaml``."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from nba_identity_lab.seasons import parse_season


class PipelineConfig(BaseModel):
    """Validated content of ``config/pipeline.yaml``. Unknown keys are rejected."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    first_season: str
    season_type: str = "Regular Season"
    request_delay_seconds: float = Field(default=1.5, ge=0)
    timeout_seconds: float = Field(default=30, gt=0)
    max_retries: int = Field(default=3, ge=1)

    @field_validator("first_season")
    @classmethod
    def _valid_season(cls, value: str) -> str:
        parse_season(value)
        return value


@dataclass(frozen=True)
class Paths:
    """Where everything lives, relative to the project root."""

    root: Path

    @property
    def config_dir(self) -> Path:
        return self.root / "config"

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def warehouse(self) -> Path:
        return self.data_dir / "warehouse.duckdb"

    @property
    def app_data_dir(self) -> Path:
        """Display-ready tables read by the Streamlit app (``nba-identity-lab export``). Computed
        results only, committed so that the deployed app can read them (decision #31)."""
        return self.root / "app" / "data"

    @property
    def methodology(self) -> Path:
        return self.config_dir / "methodology.yaml"

    @property
    def data_dictionary(self) -> Path:
        return self.root / "docs" / "DATA_DICTIONARY.md"


def find_project_root(start: Path | None = None) -> Path:
    """Walk up from ``start`` (default: current directory) to the folder holding pyproject.toml."""
    current = (start or Path.cwd()).resolve()
    for folder in (current, *current.parents):
        if (folder / "pyproject.toml").is_file():
            return folder
    raise FileNotFoundError(f"No pyproject.toml found above {current}")


def load_pipeline_config(paths: Paths) -> PipelineConfig:
    with (paths.config_dir / "pipeline.yaml").open(encoding="utf-8") as handle:
        return PipelineConfig.model_validate(yaml.safe_load(handle))

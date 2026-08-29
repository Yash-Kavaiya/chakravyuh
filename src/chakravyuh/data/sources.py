"""Dataset registry — descriptors for the public base datasets (``configs/datasets.yaml``)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from chakravyuh.config import PROJECT_ROOT

__all__ = ["DEFAULT_SOURCES", "DatasetSpec", "load_dataset_specs"]

#: Sources unified by default. PaySim is opt-in (label-leaky balance columns, simulated).
DEFAULT_SOURCES: tuple[str, ...] = ("ieee_cis", "ulb")


class DatasetSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    key: str
    kaggle: str
    kind: Literal["dataset", "competition"] = "dataset"
    files: list[str]
    license: str
    rows: int
    fraud_rate: float | None = None
    fixture: str
    optional: bool = False
    notes: str = ""


def load_dataset_specs(path: Path | None = None) -> dict[str, DatasetSpec]:
    path = path or (PROJECT_ROOT / "configs" / "datasets.yaml")
    raw = yaml.safe_load(path.read_text()) or {}
    return {key: DatasetSpec(key=key, **body) for key, body in raw.items()}

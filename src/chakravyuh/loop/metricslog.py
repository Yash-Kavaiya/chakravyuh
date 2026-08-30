"""``artifacts/runs/<run_id>.jsonl`` — one :class:`RoundMetrics` per line — plus a
``<run_id>.meta.json`` sidecar with the provenance a reader needs to trust the run.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from chakravyuh.schema.artifacts import RoundMetrics

__all__ = ["MetricsLog", "RunMeta", "read_meta", "read_metrics"]


class RunMeta(BaseModel):
    """Provenance sidecar — everything except the per-round numbers."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    git_sha: str
    config_hash: str
    seed: int
    n_rounds: int
    dataset_rows: int
    agent_modes: dict[str, str]
    created_at: datetime


class MetricsLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    @property
    def meta_path(self) -> Path:
        return self.path.with_name(self.path.stem + ".meta.json")

    def append(self, metrics: RoundMetrics) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(metrics.model_dump_json() + "\n")

    def write_meta(self, meta: RunMeta) -> None:
        self.meta_path.parent.mkdir(parents=True, exist_ok=True)
        self.meta_path.write_text(meta.model_dump_json(indent=2))


def read_metrics(path: Path) -> list[RoundMetrics]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [RoundMetrics.model_validate_json(line) for line in lines if line.strip()]


def read_meta(path: Path) -> RunMeta:
    return RunMeta.model_validate_json(Path(path).read_text(encoding="utf-8"))

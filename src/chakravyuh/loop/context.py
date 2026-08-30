"""``RoundContext`` — the shared state every phase of every round reads and mutates,
and ``LoopConfig`` — the knobs that shape a run.

Time is pinned to a fixed epoch so ``chakra loop run --seed X`` twice produces a
byte-identical metrics log.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from pydantic import BaseModel, ConfigDict, Field

from chakravyuh.agents.base import AgentContext
from chakravyuh.config import PROJECT_ROOT
from chakravyuh.genome.store import GenomeStore
from chakravyuh.telemetry import TelemetryBus

__all__ = ["EPOCH", "LoopConfig", "RoundContext"]

EPOCH = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)


class LoopConfig(BaseModel):
    """Round count and per-phase sizing — from ``configs/loop.yaml`` ``loop:`` block."""

    model_config = ConfigDict(extra="forbid")

    rounds: int = 5
    n_focus: int = 2
    n_per_vector: int = 700
    generate_retries: int = 2
    holdout_frac: float = 0.3
    scout_each_round: bool = True
    evasion_status_threshold: float = 0.5
    model: dict[str, Any] = Field(default_factory=dict)
    fidelity: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def load(cls, path: Path | None = None) -> LoopConfig:
        path = path or (PROJECT_ROOT / "configs" / "loop.yaml")
        data = yaml.safe_load(path.read_text()) if path.exists() else {}
        return cls.model_validate((data or {}).get("loop", {}))


@dataclass
class RoundContext:
    run_id: str
    genome: GenomeStore
    real: pd.DataFrame
    out_dir: Path
    cfg: LoopConfig
    seed: int = 42
    telemetry: TelemetryBus | None = None
    agent_modes: dict[str, str] = field(default_factory=dict)
    _synthetic: list[Path] = field(default_factory=list, repr=False)
    _curriculum: list[Path] = field(default_factory=list, repr=False)

    def clock(self, round_id: int) -> dt.datetime:
        return EPOCH + dt.timedelta(hours=round_id)

    @property
    def as_of(self) -> dt.datetime:
        return EPOCH

    def agent_ctx(self, round_id: int) -> AgentContext:
        return AgentContext(
            run_id=self.run_id,
            round_id=round_id,
            genome=self.genome,
            telemetry=self.telemetry,
            workdir=self.out_dir,
            seed=self.seed,
            config={
                "model": dict(self.cfg.model),
                "fidelity": dict(self.cfg.fidelity),
                "agent_mode": dict(self.agent_modes),
            },
            rng=np.random.default_rng(self.seed + 7919 * (round_id + 1)),
        )

    def record_synthetic(self, folder: Path) -> None:
        self._synthetic.append(Path(folder))

    def record_curriculum(self, folder: Path) -> None:
        self._curriculum.append(Path(folder))

    @property
    def synthetic_folders(self) -> list[Path]:
        return list(self._synthetic)

    @property
    def curriculum_folders(self) -> list[Path]:
        return list(self._curriculum)

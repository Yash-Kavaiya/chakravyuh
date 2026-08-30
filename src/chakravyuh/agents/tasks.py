"""Typed inputs for the agent roles that need more than a bare value."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from chakravyuh.detect.metrics import DetectorMetrics
from chakravyuh.schema.artifacts import EvasionResult, FeatureSpec, SimSpec
from chakravyuh.schema.genome import AttackVector

__all__ = [
    "ArchitectTask",
    "AuditTask",
    "EvasionTask",
    "PolicyTask",
    "RefereeTask",
    "SynthesisTask",
    "TrainTask",
]


@dataclass
class ArchitectTask:
    vector: AttackVector
    n_records: int = 4000


@dataclass
class SynthesisTask:
    vector: AttackVector
    spec: SimSpec
    generator: str = "rail_sim"


@dataclass
class AuditTask:
    real: pd.DataFrame
    batch: pd.DataFrame
    batch_id: str


@dataclass
class TrainTask:
    frame: pd.DataFrame
    feature_spec: FeatureSpec | None = None


@dataclass
class PolicyTask:
    model_dir: Path
    sample: pd.DataFrame
    top_k: int = 5


@dataclass
class EvasionTask:
    model_dir: Path
    batch: pd.DataFrame | None = None
    vectors: list[AttackVector] | None = None


@dataclass
class RefereeTask:
    detector_version: str
    genome_version: int
    metrics: DetectorMetrics
    evasion: EvasionResult
    fidelity_pass_rate: float
    focus_vector_ids: list[str] = field(default_factory=list)
    p50_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    notes: str = ""

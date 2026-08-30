"""Typed tool wrappers around pipeline functions, with range checks.

Scout has no write tool. Grounder still validates proposed vectors.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from chakravyuh.fidelity.gate import FidelityGate
from chakravyuh.generate.assemble import AssembledBatch, assemble_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.redteam.evasion import EvasionContext, EvasionEngine, Scorer
from chakravyuh.schema.artifacts import EvasionResult, FidelityReport, SimSpec
from chakravyuh.schema.genome import AttackVector

__all__ = [
    "MAX_N_RECORDS",
    "MAX_SEED",
    "assemble_batch_tool",
    "evaluate_fidelity_tool",
    "run_evasion_tool",
    "spec_from_vector_tool",
]

MAX_N_RECORDS = 100_000
MAX_SEED = 2**31


def _as_vector(vector: AttackVector | dict[str, Any]) -> AttackVector:
    if isinstance(vector, AttackVector):
        return vector
    return AttackVector.model_validate(vector)


def spec_from_vector_tool(
    vector: AttackVector | dict[str, Any],
    *,
    n_records: int,
    seed: int,
) -> SimSpec:
    if not 1 <= int(n_records) <= MAX_N_RECORDS:
        raise ValueError(f"n_records {n_records} out of range [1, {MAX_N_RECORDS}]")
    if not 0 <= int(seed) < MAX_SEED:
        raise ValueError(f"seed {seed} out of range [0, {MAX_SEED})")
    return spec_from_vector(_as_vector(vector), n_records=int(n_records), seed=int(seed))


def assemble_batch_tool(
    vector: AttackVector | dict[str, Any],
    spec: SimSpec,
    *,
    generator: str = "rail_sim",
) -> AssembledBatch:
    if spec.n_records < 1 or spec.n_records > MAX_N_RECORDS:
        raise ValueError(f"spec.n_records {spec.n_records} out of range")
    return assemble_batch(_as_vector(vector), spec, generator=generator)


def evaluate_fidelity_tool(
    real: pd.DataFrame,
    synth: pd.DataFrame,
    *,
    batch_id: str,
    round_id: int,
    gate: FidelityGate | None = None,
) -> FidelityReport:
    if real.empty or synth.empty:
        raise ValueError("real and synth frames must be non-empty")
    if round_id < 0:
        raise ValueError("round_id must be >= 0")
    if not batch_id:
        raise ValueError("batch_id is required")
    return (gate or FidelityGate()).evaluate(real, synth, batch_id=batch_id, round_id=round_id)


def run_evasion_tool(
    detector: Scorer,
    vectors: list[AttackVector],
    ctx: EvasionContext | None = None,
    engine: EvasionEngine | None = None,
) -> EvasionResult:
    if not vectors:
        raise ValueError("vectors must be non-empty")
    return (engine or EvasionEngine()).run(detector, list(vectors), ctx or EvasionContext())

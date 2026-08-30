"""The four phases of one round: identify, generate, defend, arbitrate.

Every phase talks to the mesh only through ``make_agent`` and the typed task /
output models, so the ADK swap in Phase 11 changes nothing here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from chakravyuh.agents.registry import make_agent
from chakravyuh.agents.tasks import (
    ArchitectTask,
    AuditTask,
    EvasionTask,
    PolicyTask,
    RefereeTask,
    SynthesisTask,
    TrainTask,
)
from chakravyuh.data.splits import temporal_split
from chakravyuh.detect.metrics import DetectorMetrics
from chakravyuh.detect.model import Detector
from chakravyuh.generate.spec import attack_class_of
from chakravyuh.genome import queries
from chakravyuh.loop.context import RoundContext
from chakravyuh.schema.artifacts import EvasionResult, RoundMetrics
from chakravyuh.schema.enums import GenomeStatus, GenomeTarget

__all__ = ["DefendResult", "arbitrate", "defend", "generate", "identify"]

_CURRICULUM_REPEAT = 3  # crude up-weighting: fold the curriculum in this many times


@dataclass
class DefendResult:
    model_dir: Path
    detector_version: str
    metrics: DetectorMetrics


def identify(ctx: RoundContext, round_id: int) -> list[str]:
    """Harvest + ground new candidates, rank the genome, return the focus vectors."""

    actx = ctx.agent_ctx(round_id)

    if ctx.cfg.scout_each_round:
        candidates = make_agent("scout").run(None, actx).output
        grounded = make_agent("grounder").run(candidates, actx).output
        known = {v.vector_id for v in ctx.genome.list_vectors()}
        for vector in grounded:
            if vector.vector_id not in known:
                ctx.genome.add_vector(vector)

    ranked = make_agent("critic").run(ctx.genome.list_vectors(), actx).output
    for vector in ranked:
        ctx.genome.set_rank(vector.vector_id, vector.rank)

    return queries.focus_vectors(ctx.genome, ctx.cfg.n_focus)


def generate(ctx: RoundContext, round_id: int, focus_ids: list[str]) -> float:
    """Synthesise + gate a batch per focus vector. Returns the fidelity pass rate."""

    actx = ctx.agent_ctx(round_id)
    passed = 0

    for vector_id in focus_ids:
        vector = ctx.genome.get(vector_id)
        chosen_folder: Path | None = None
        vector_passed = False

        for attempt in range(ctx.cfg.generate_retries + 1):
            spec = (
                make_agent("scenario_architect")
                .run(ArchitectTask(vector=vector, n_records=ctx.cfg.n_per_vector), actx)
                .output
            )
            spec = spec.model_copy(update={"as_of": ctx.as_of, "rng_seed": spec.rng_seed + attempt})
            manifest = (
                make_agent("synthesist").run(SynthesisTask(vector=vector, spec=spec), actx).output
            )
            folder = ctx.out_dir / "synthetic" / manifest.batch_id
            records = pd.read_parquet(folder / "records.parquet")
            report = (
                make_agent("fidelity_auditor")
                .run(AuditTask(real=ctx.real, batch=records, batch_id=manifest.batch_id), actx)
                .output
            )

            chosen_folder = chosen_folder or folder
            if report.passed:
                chosen_folder, vector_passed = folder, True
                break

        if chosen_folder is not None:
            ctx.record_synthetic(chosen_folder)
        if vector_passed:
            passed += 1
        if ctx.genome.get(vector_id).status is GenomeStatus.SEEDED:
            queries.advance(ctx.genome, vector_id, round_id)  # SEEDED -> SIMULATED

    return passed / len(focus_ids) if focus_ids else 1.0


def _training_frame(ctx: RoundContext) -> pd.DataFrame:
    train, _ = temporal_split(
        ctx.real.sort_values("timestamp", kind="stable").reset_index(drop=True),
        test_frac=ctx.cfg.holdout_frac,
    )
    frames = [train]
    for folder in ctx.synthetic_folders:
        frames.append(pd.read_parquet(folder / "records.parquet"))
    for folder in ctx.curriculum_folders:
        curriculum = pd.read_parquet(folder / "records.parquet")
        curriculum = curriculum.drop(columns=["sample_weight"], errors="ignore")
        frames.extend([curriculum] * _CURRICULUM_REPEAT)
    return pd.concat(frames, ignore_index=True)


def defend(ctx: RoundContext, round_id: int) -> DefendResult:
    """Retrain on real + accumulated synthetic + curriculum; evaluate on a real hold-out."""

    actx = ctx.agent_ctx(round_id)
    train_frame = _training_frame(ctx)
    _, holdout = temporal_split(
        ctx.real.sort_values("timestamp", kind="stable").reset_index(drop=True),
        test_frac=ctx.cfg.holdout_frac,
    )

    feature_spec = make_agent("feature_smith").run(train_frame, actx).output
    card = (
        make_agent("trainer")
        .run(TrainTask(frame=train_frame, feature_spec=feature_spec), actx)
        .output
    )
    model_dir = ctx.out_dir / "models" / card.model_version

    metrics = Detector.load(model_dir).evaluate(holdout)
    make_agent("policy_explain").run(PolicyTask(model_dir=model_dir, sample=holdout.head(5)), actx)
    return DefendResult(
        model_dir=model_dir, detector_version=f"det_r{round_id:03d}", metrics=metrics
    )


def _advance_status(ctx: RoundContext, vector_id: str, evasion: EvasionResult) -> None:
    status = ctx.genome.get(vector_id).status
    if status is GenomeStatus.SIMULATED:
        queries.advance(ctx.genome, vector_id, ctx.genome.version)  # -> DEFENDED
        status = GenomeStatus.DEFENDED
    if status is GenomeStatus.DEFENDED:
        cls = attack_class_of(ctx.genome.get(vector_id))
        if evasion.by_class.get(cls, 0.0) >= ctx.cfg.evasion_status_threshold:
            queries.advance(ctx.genome, vector_id, ctx.genome.version)  # -> EVADING


def arbitrate(
    ctx: RoundContext,
    round_id: int,
    defended: DefendResult,
    focus_ids: list[str],
    fidelity_pass_rate: float,
) -> RoundMetrics:
    """Red-team the fresh detector, advance the genome, score the round."""

    actx = ctx.agent_ctx(round_id)
    focus_vectors = [
        ctx.genome.get(v) for v in focus_ids if ctx.genome.get(v).target is GenomeTarget.RAIL
    ]
    evasion: EvasionResult = (
        make_agent("evasion_agent")
        .run(EvasionTask(model_dir=defended.model_dir, vectors=focus_vectors), actx)
        .output
    )
    if evasion.curriculum_batch_id:
        ctx.record_curriculum(ctx.out_dir / "synthetic" / evasion.curriculum_batch_id)

    for vector_id in focus_ids:
        _advance_status(ctx, vector_id, evasion)

    referee_out: RoundMetrics = (
        make_agent("referee")
        .run(
            RefereeTask(
                detector_version=defended.detector_version,
                genome_version=ctx.genome.version,
                metrics=defended.metrics,
                evasion=evasion,
                fidelity_pass_rate=fidelity_pass_rate,
                focus_vector_ids=focus_ids,
            ),
            actx,
        )
        .output
    )

    ctx.genome.snapshot(
        round_id, out_dir=ctx.out_dir / "snapshots", created_at=ctx.clock(round_id)
    )
    return referee_out.model_copy(
        update={
            "timestamp": ctx.clock(round_id),
            "detector_version": defended.detector_version,
            "genome_version": ctx.genome.version,
        }
    )

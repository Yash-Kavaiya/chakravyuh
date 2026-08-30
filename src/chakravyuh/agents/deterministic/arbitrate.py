"""Arbiter-phase agents: Evasion Agent (deterministic stub) and Referee."""

from __future__ import annotations

import datetime as dt

import numpy as np

from chakravyuh.agents.base import AgentContext, DeterministicAgent
from chakravyuh.agents.tasks import EvasionTask, RefereeTask
from chakravyuh.detect.model import Detector
from chakravyuh.genome.queries import advance, focus_vectors
from chakravyuh.redteam.evasion import EvasionContext, EvasionEngine
from chakravyuh.schema.artifacts import EvasionResult, RoundMetrics
from chakravyuh.schema.enums import AttackClass, GenomeStatus

__all__ = ["EvasionAgentDet", "RefereeAgent"]

_FOCUS_K = 3


class EvasionAgentDet(DeterministicAgent):
    """Red-team the deployed detector.

    With ``task.vectors`` it runs the full :class:`EvasionEngine` (mutate +
    curriculum); with only ``task.batch`` it falls back to a miss-rate probe.
    """

    name = "evasion_agent"

    def act(self, task: EvasionTask, ctx: AgentContext) -> EvasionResult:
        detector = Detector.load(task.model_dir)

        if task.vectors:
            out_root = ctx.out_dir("synthetic") if ctx.workdir is not None else None
            engine_ctx = EvasionContext(round_id=ctx.round_id, rng=ctx.rng, out_root=out_root)
            return EvasionEngine().run(detector, task.vectors, engine_ctx)

        if task.batch is None:
            return EvasionResult(round_id=ctx.round_id, probes=0, evasion_rate=0.0)
        fraud = task.batch[task.batch["label"].astype(str) == "FRAUD"]
        if fraud.empty:
            return EvasionResult(round_id=ctx.round_id, probes=0, evasion_rate=0.0)

        proba = detector.predict_proba(fraud)
        missed = proba < detector.threshold
        by_class: dict[AttackClass, float] = {}
        for cls in sorted(set(fraud["attack_class"].astype(str))):
            mask = (fraud["attack_class"].astype(str) == cls).to_numpy()
            if mask.any() and cls in AttackClass.__members__:
                by_class[AttackClass(cls)] = float(missed[mask].mean())

        return EvasionResult(
            round_id=ctx.round_id,
            probes=len(fraud),
            survivors=[],
            evasion_rate=float(np.mean(missed)),
            by_class=by_class,
            curriculum_batch_id=None,
        )


class RefereeAgent(DeterministicAgent):
    """Score the round into a RoundMetrics line and advance the genome."""

    name = "referee"

    def act(self, task: RefereeTask, ctx: AgentContext) -> RoundMetrics:
        metrics = task.metrics
        recall = metrics.recall_at_1pct_fpr

        if ctx.genome is not None:
            for vector_id in task.focus_vector_ids:
                try:
                    ctx.genome.record_recall(vector_id, ctx.round_id, recall, metrics.fpr_budget)
                    if ctx.genome.get(vector_id).status in (
                        GenomeStatus.SEEDED,
                        GenomeStatus.SIMULATED,
                    ):
                        advance(ctx.genome, vector_id, ctx.round_id)
                except (KeyError, ValueError):
                    continue

        genome_version = ctx.genome.version if ctx.genome is not None else task.genome_version
        focus_next = (
            focus_vectors(ctx.genome, _FOCUS_K)
            if ctx.genome is not None
            else task.focus_vector_ids[:_FOCUS_K]
        )

        return RoundMetrics(
            run_id=ctx.run_id,
            round_id=ctx.round_id,
            timestamp=dt.datetime.now(dt.UTC),
            detector_version=task.detector_version,
            genome_version=genome_version,
            pr_auc=metrics.pr_auc,
            recall_at_1pct_fpr=recall,
            recall_at_0p1pct_fpr=metrics.recall_at_0p1pct_fpr,
            per_class_recall=dict(metrics.per_class_recall),
            fpr_actual=metrics.fpr_budget,
            ece=metrics.ece,
            p50_latency_ms=task.p50_latency_ms,
            p99_latency_ms=task.p99_latency_ms,
            evasion_rate=task.evasion.evasion_rate,
            surviving_variants=len(task.evasion.survivors),
            fidelity_pass_rate=task.fidelity_pass_rate,
            focus_next=focus_next,
            agent_mode=dict(ctx.config.get("agent_mode", {})),
            notes=task.notes,
        )

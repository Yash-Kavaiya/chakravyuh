"""Generate-phase agents: Scenario Architect, Synthesist, Fidelity Auditor."""

from __future__ import annotations

from chakravyuh.agents.base import AgentContext, DeterministicAgent
from chakravyuh.agents.tasks import ArchitectTask, AuditTask, SynthesisTask
from chakravyuh.detect.train import ModelConfig
from chakravyuh.fidelity.gate import FidelityConfig, FidelityGate
from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.batch import write_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.artifacts import FidelityReport, SimSpec, SyntheticBatchManifest

__all__ = ["FidelityAuditorAgent", "ScenarioArchitectAgent", "SynthesistAgent"]


class ScenarioArchitectAgent(DeterministicAgent):
    """Derive a :class:`SimSpec` from the vector's ``sim_params`` (deterministic stub)."""

    name = "scenario_architect"

    def act(self, task: ArchitectTask, ctx: AgentContext) -> SimSpec:
        seed = int(ctx.rng.integers(0, 2**31))
        return spec_from_vector(task.vector, n_records=task.n_records, seed=seed)


class SynthesistAgent(DeterministicAgent):
    """Assemble a labelled batch and persist it under ``<workdir>/synthetic/``."""

    name = "synthesist"

    def act(self, task: SynthesisTask, ctx: AgentContext) -> SyntheticBatchManifest:
        batch = assemble_batch(task.vector, task.spec, generator=task.generator, rng=ctx.rng)
        return write_batch(
            batch, task.spec, round_id=ctx.round_id, out_root=ctx.out_dir("synthetic")
        )


class FidelityAuditorAgent(DeterministicAgent):
    """Gate a batch against real data; emit a :class:`FidelityReport`."""

    name = "fidelity_auditor"

    def act(self, task: AuditTask, ctx: AgentContext) -> FidelityReport:
        cfg = FidelityConfig.model_validate(ctx.config.get("fidelity", {}))
        model_cfg = ctx.config.get("model")
        utility_cfg = ModelConfig.model_validate(model_cfg) if model_cfg else None
        gate = FidelityGate(cfg, utility_cfg=utility_cfg)
        return gate.evaluate(task.real, task.batch, batch_id=task.batch_id, round_id=ctx.round_id)

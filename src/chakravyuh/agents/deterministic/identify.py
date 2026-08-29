"""Identify-phase agents: Scout, Grounder, Critic."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from chakravyuh.agents.base import AgentContext, DeterministicAgent
from chakravyuh.config import PROJECT_ROOT
from chakravyuh.genome.queries import priority
from chakravyuh.schema.genome import AttackVector

__all__ = ["CriticAgent", "GrounderAgent", "ScoutAgent"]

_DEFAULT_INTEL = PROJECT_ROOT / "configs" / "threat_intel.yaml"


class ScoutAgent(DeterministicAgent):
    """Read the static threat-intel file into speculative candidate vectors.

    Scout never writes to the genome and never gates — Grounder validates.
    """

    name = "scout"

    def act(self, task: Any, ctx: AgentContext) -> list[AttackVector]:
        path = Path(ctx.config.get("threat_intel_path", _DEFAULT_INTEL))
        if not path.exists():
            return []
        raw = yaml.safe_load(path.read_text()) or {}
        candidates: list[AttackVector] = []
        skipped = 0
        for entry in raw.get("candidates", []):
            data = {
                **entry,
                "speculative": True,
                "created_round": ctx.round_id,
                "updated_round": ctx.round_id,
            }
            try:
                candidates.append(AttackVector.model_validate(data))
            except ValidationError:
                skipped += 1
        if skipped and ctx.telemetry is not None:
            ctx.telemetry.emit(
                self.name, "skipped_candidates", {"n": skipped}, round_id=ctx.round_id
            )
        return candidates


class GrounderAgent(DeterministicAgent):
    """Validate candidates against the canonical schema; mark them speculative."""

    name = "grounder"

    def act(
        self, task: list[AttackVector | dict[str, Any]], ctx: AgentContext
    ) -> list[AttackVector]:
        grounded: list[AttackVector] = []
        rejected: list[str] = []
        for candidate in task or []:
            try:
                vector = (
                    candidate
                    if isinstance(candidate, AttackVector)
                    else AttackVector.model_validate(candidate)
                )
            except ValidationError as exc:
                cid = candidate.get("vector_id", "?") if isinstance(candidate, dict) else "?"
                rejected.append(f"{cid}: {exc.error_count()} error(s)")
                continue
            grounded.append(vector.model_copy(update={"speculative": True}))
        if rejected and ctx.telemetry is not None:
            ctx.telemetry.emit(self.name, "rejected", {"items": rejected}, round_id=ctx.round_id)
        return grounded


class CriticAgent(DeterministicAgent):
    """Score candidates by :func:`genome.queries.priority` and rank them."""

    name = "critic"

    def act(self, task: list[AttackVector], ctx: AgentContext) -> list[AttackVector]:
        ranked = [v.model_copy(update={"rank": priority(v)}) for v in task or []]
        ranked.sort(key=lambda v: (-v.rank, v.vector_id))
        return ranked

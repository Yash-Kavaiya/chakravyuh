"""LLM Scenario Architect: may choose n_records/seed; must call spec_from_vector."""

from __future__ import annotations

from typing import Any, cast

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.llm.cassette import CassetteAgent
from chakravyuh.agents.llm.tools import spec_from_vector_tool
from chakravyuh.agents.tasks import ArchitectTask
from chakravyuh.schema.artifacts import AgentMode, SimSpec

__all__ = ["ScenarioArchitectLLM"]


class ScenarioArchitectLLM:
    name = "scenario_architect"
    mode: AgentMode = "llm"

    def __init__(self, *, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    def act(self, task: ArchitectTask, ctx: AgentContext) -> SimSpec:
        try:
            raw = CassetteAgent("scenario_architect", config=self.config).act(task, ctx)
            return cast(SimSpec, raw)
        except FileNotFoundError:
            seed = int(ctx.rng.integers(0, 2**31))
            return spec_from_vector_tool(task.vector, n_records=task.n_records, seed=seed)

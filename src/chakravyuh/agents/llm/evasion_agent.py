"""LLM Evasion Agent: must call EvasionEngine when vectors are supplied."""

from __future__ import annotations

from typing import Any, cast

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.llm.cassette import CassetteAgent
from chakravyuh.agents.llm.tools import run_evasion_tool
from chakravyuh.agents.tasks import EvasionTask
from chakravyuh.detect.model import Detector
from chakravyuh.redteam.evasion import EvasionContext
from chakravyuh.schema.artifacts import AgentMode, EvasionResult

__all__ = ["EvasionLLM"]


class EvasionLLM:
    name = "evasion_agent"
    mode: AgentMode = "llm"

    def __init__(self, *, config: dict[str, Any] | None = None) -> None:
        self.config = config or {}

    def act(self, task: EvasionTask, ctx: AgentContext) -> EvasionResult:
        if task.vectors:
            detector = Detector.load(task.model_dir)
            engine_ctx = EvasionContext(round_id=ctx.round_id, rng=ctx.rng)
            return run_evasion_tool(detector, task.vectors, engine_ctx)
        try:
            raw = CassetteAgent("evasion_agent", config=self.config).act(task, ctx)
            return cast(EvasionResult, raw)
        except FileNotFoundError:
            return EvasionResult(round_id=ctx.round_id, probes=0, evasion_rate=0.0)

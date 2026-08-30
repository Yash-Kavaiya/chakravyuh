"""LLM agent implementations (Phase 11). Scout / Architect / Evasion."""

from __future__ import annotations

import os
from typing import Any

from chakravyuh.agents.base import Agent, AgentContext
from chakravyuh.agents.deterministic import DETERMINISTIC_AGENTS
from chakravyuh.agents.llm.fallback import with_fallback
from chakravyuh.schema.artifacts import AgentMode, AgentResult

__all__ = ["make_llm_agent", "with_fallback"]


class RaisingStub:
    """Used when google-adk is missing or the kill-switch is on."""

    mode: AgentMode = "llm"

    def __init__(self, name: str) -> None:
        self.name = name

    def act(self, task: Any, ctx: AgentContext) -> Any:
        raise RuntimeError("LLM backend unavailable; falling back")

    def run(self, task: Any, ctx: AgentContext) -> AgentResult:
        raise RuntimeError("LLM backend unavailable; falling back")


def _timeouts(name: str, config: dict[str, Any] | None) -> tuple[float, int]:
    per = (config or {}).get("agents", {}).get(name, {})
    return float(per.get("timeout_s", 20.0)), int(per.get("retries", 1))


def _backend(name: str, config: dict[str, Any] | None) -> Agent:
    if os.environ.get("CHAKRA_LLM_KILL_SWITCH") == "1":
        return RaisingStub(name)  # type: ignore[return-value]
    try:
        from chakravyuh.agents.llm.evasion_agent import EvasionLLM
        from chakravyuh.agents.llm.scenario_architect import ScenarioArchitectLLM
        from chakravyuh.agents.llm.scout import ScoutLLM

        builders = {
            "scout": ScoutLLM,
            "scenario_architect": ScenarioArchitectLLM,
            "evasion_agent": EvasionLLM,
        }
        return builders[name](config=config)
    except Exception:
        return RaisingStub(name)  # type: ignore[return-value]


def make_llm_agent(name: str, *, config: dict[str, Any] | None = None) -> Agent:
    if name not in DETERMINISTIC_AGENTS:
        raise KeyError(f"unknown agent {name!r}")
    det = DETERMINISTIC_AGENTS[name]()
    timeout_s, retries = _timeouts(name, config)
    return with_fallback(_backend(name, config), det, timeout_s=timeout_s, retries=retries)

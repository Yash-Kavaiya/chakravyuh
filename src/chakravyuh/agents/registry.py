"""``make_agent(name, mode)`` — the single seam the loop and the ADK swap share.

``mode`` resolves from the argument, then ``CHAKRA_AGENT_MODE``, then
``configs/loop.yaml`` (`agents.<name>.mode`), then ``deterministic``. Only Scout,
Scenario Architect and Evasion Agent have an ``llm/`` implementation (Phase 11);
every other role raises on ``mode="llm"``.
"""

from __future__ import annotations

import os
from typing import Any

from chakravyuh.agents.base import Agent
from chakravyuh.agents.deterministic import DETERMINISTIC_AGENTS
from chakravyuh.schema.artifacts import AgentMode

__all__ = ["AGENT_NAMES", "LLM_CAPABLE", "make_agent"]

AGENT_NAMES: tuple[str, ...] = tuple(DETERMINISTIC_AGENTS)
LLM_CAPABLE: frozenset[str] = frozenset({"scout", "scenario_architect", "evasion_agent"})


def _resolve_mode(name: str, mode: AgentMode | None, config: dict[str, Any] | None) -> AgentMode:
    if mode is not None:
        return mode
    per_agent = (config or {}).get("agents", {}).get(name, {})
    if "mode" in per_agent:
        chosen = per_agent["mode"]
        return "llm" if chosen == "llm" else "deterministic"
    env = os.environ.get("CHAKRA_AGENT_MODE")
    return "llm" if env == "llm" else "deterministic"


def make_agent(
    name: str,
    mode: AgentMode | None = None,
    *,
    config: dict[str, Any] | None = None,
) -> Agent:
    """Build the agent for ``name`` in the resolved mode."""

    if name not in DETERMINISTIC_AGENTS:
        raise KeyError(f"unknown agent {name!r}; choose from {AGENT_NAMES}")

    if _resolve_mode(name, mode, config) == "llm":
        if name not in LLM_CAPABLE:
            raise ValueError(
                f"agent {name!r} has no LLM implementation "
                f"(only {sorted(LLM_CAPABLE)} do); use mode='deterministic'"
            )
        try:
            from chakravyuh.agents import llm  # type: ignore[attr-defined]
        except ImportError as exc:  # Phase 11 adds chakravyuh.agents.llm
            raise NotImplementedError(
                f"LLM agent {name!r} arrives in Phase 11 (ADK + Gemini)"
            ) from exc
        agent: Agent = llm.make_llm_agent(name, config=config)  # pragma: no cover - until Phase 11
        return agent

    return DETERMINISTIC_AGENTS[name]()

"""LLM fallback wrapper: Boom.act raises -> deterministic result."""

from __future__ import annotations

from typing import Any

from chakravyuh.agents.base import Agent, AgentContext, DeterministicAgent
from chakravyuh.agents.llm.fallback import with_fallback
from chakravyuh.agents.registry import make_agent
from chakravyuh.schema.artifacts import AgentResult


class Boom:
    name = "boom"
    mode = "llm"

    def act(self, task: Any, ctx: AgentContext) -> Any:
        raise RuntimeError("boom")


class Ok(DeterministicAgent):
    name = "ok"

    def act(self, task: Any, ctx: AgentContext) -> str:
        return "safe"


class Slow:
    name = "slow"
    mode = "llm"

    def act(self, task: Any, ctx: AgentContext) -> Any:
        import time as _t

        _t.sleep(2.0)
        return "late"


def test_boom_act_falls_back_to_deterministic() -> None:
    wrapped = with_fallback(Boom(), Ok(), timeout_s=5.0, retries=0)  # type: ignore[arg-type]
    result = wrapped.run(None, AgentContext(run_id="r", round_id=0))
    assert isinstance(result, AgentResult)
    assert result.ok is True
    assert result.output == "safe"
    assert result.mode == "deterministic"


def test_timeout_falls_back_to_deterministic() -> None:
    wrapped = with_fallback(Slow(), Ok(), timeout_s=0.2, retries=0)  # type: ignore[arg-type]
    result = wrapped.run(None, AgentContext(run_id="r", round_id=0))
    assert result.ok is True
    assert result.output == "safe"
    assert result.mode == "deterministic"


def test_make_agent_llm_no_longer_raises() -> None:
    agent = make_agent("scout", "llm")
    assert isinstance(agent, Agent)
    assert agent.name == "scout"


def test_successful_llm_keeps_llm_mode() -> None:
    class Echo:
        name = "echo"
        mode = "llm"

        def act(self, task: Any, ctx: AgentContext) -> str:
            return "from-llm"

    wrapped = with_fallback(Echo(), Ok(), retries=0)  # type: ignore[arg-type]
    result = wrapped.run(None, AgentContext(run_id="r", round_id=0))
    assert result.ok is True
    assert result.output == "from-llm"
    assert result.mode == "llm"

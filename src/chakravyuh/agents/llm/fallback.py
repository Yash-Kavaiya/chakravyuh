"""Fallback wrapper: LLM raise/timeout -> deterministic twin."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from typing import Any

from chakravyuh.agents.base import Agent, AgentContext
from chakravyuh.schema.artifacts import AgentMode, AgentResult

__all__ = ["with_fallback"]


def _invoke(agent: Agent, task: Any, ctx: AgentContext) -> Any:
    act = getattr(agent, "act", None)
    if callable(act):
        return act(task, ctx)
    result = agent.run(task, ctx)
    if not result.ok:
        err = "llm failed"
        if result.events:
            err = str(result.events[-1].payload.get("error", err))
        raise RuntimeError(err)
    return result.output


def _call_with_timeout(fn: Any, timeout_s: float) -> Any:
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn)
        try:
            return future.result(timeout=timeout_s)
        except FuturesTimeout as exc:
            raise TimeoutError(f"LLM timed out after {timeout_s}s") from exc


class FallbackAgent:
    def __init__(
        self,
        llm: Agent,
        deterministic: Agent,
        *,
        timeout_s: float = 20.0,
        retries: int = 1,
    ) -> None:
        self.llm = llm
        self.deterministic = deterministic
        self.timeout_s = timeout_s
        self.retries = retries
        self.name = getattr(llm, "name", None) or deterministic.name
        self.mode: AgentMode = "llm"

    def run(self, task: Any, ctx: AgentContext) -> AgentResult:
        attempts = max(self.retries, 0) + 1
        for _ in range(attempts):
            started = time.perf_counter()
            try:
                output = _call_with_timeout(lambda: _invoke(self.llm, task, ctx), self.timeout_s)
            except Exception:
                continue
            latency_ms = (time.perf_counter() - started) * 1000.0
            return AgentResult(
                agent=self.name,
                ok=True,
                output=output,
                latency_ms=latency_ms,
                mode="llm",
            )
        result = self.deterministic.run(task, ctx)
        return result.model_copy(update={"mode": "deterministic"})


def with_fallback(
    llm: Agent,
    deterministic: Agent,
    *,
    timeout_s: float = 20.0,
    retries: int = 1,
) -> Agent:
    return FallbackAgent(llm, deterministic, timeout_s=timeout_s, retries=retries)

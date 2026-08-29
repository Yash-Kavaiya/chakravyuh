"""The agent contract.

Every role is an :class:`Agent`: ``run(task, ctx) -> AgentResult``. The loop
imports only ``Agent``, ``AgentResult``, ``make_agent`` and the typed output
models — never a concrete agent — so the ADK/Gemini swap in Phase 11 is a config
change. :class:`DeterministicAgent` wraps ``act`` with timing and telemetry so
every implementation gets the same envelope.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import numpy as np

from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.artifacts import AgentMode, AgentResult, TelemetryEvent
from chakravyuh.telemetry import TelemetryBus

__all__ = ["Agent", "AgentContext", "DeterministicAgent"]


_UNSEEDED = object()


@dataclass
class AgentContext:
    """Shared per-round state handed to every agent.

    ``rng`` defaults to a generator seeded from ``seed`` + ``round_id`` so a
    fresh context is reproducible; the loop passes its own generator to thread
    one stream across rounds.
    """

    run_id: str = "run"
    round_id: int = 0
    genome: GenomeStore | None = None
    telemetry: TelemetryBus | None = None
    workdir: Path | None = None
    seed: int = 42
    config: dict[str, Any] = field(default_factory=dict)
    rng: np.random.Generator = field(default=_UNSEEDED, repr=False)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.rng is _UNSEEDED:
            self.rng = np.random.default_rng(self.seed + self.round_id)

    def out_dir(self, *parts: str) -> Path:
        base = self.workdir or Path.cwd()
        path = base.joinpath(*parts)
        path.mkdir(parents=True, exist_ok=True)
        return path


@runtime_checkable
class Agent(Protocol):
    name: str
    mode: AgentMode

    def run(self, task: Any, ctx: AgentContext) -> AgentResult: ...


class DeterministicAgent:
    """Base class: implement :meth:`act`; get timing + telemetry for free."""

    name: str = "agent"
    mode: AgentMode = "deterministic"

    def act(self, task: Any, ctx: AgentContext) -> Any:
        """Do the work and return the role's typed output."""

        raise NotImplementedError(f"{type(self).__name__}.act is not implemented")

    def run(self, task: Any, ctx: AgentContext) -> AgentResult:
        events: list[TelemetryEvent] = []

        def emit(kind: str, payload: dict[str, Any] | None = None) -> None:
            if ctx.telemetry is not None:
                events.append(ctx.telemetry.emit(self.name, kind, payload, round_id=ctx.round_id))

        emit("agent_start")
        started = time.perf_counter()
        output: Any = None
        ok = True
        error: str | None = None
        try:
            output = self.act(task, ctx)
        except Exception as exc:
            ok = False
            error = f"{type(exc).__name__}: {exc}"
        latency_ms = (time.perf_counter() - started) * 1000.0

        payload: dict[str, Any] = {"latency_ms": round(latency_ms, 3), "ok": ok}
        if error is not None:
            payload["error"] = error
        emit("agent_end", payload)

        return AgentResult(
            agent=self.name,
            ok=ok,
            output=output,
            events=events,
            latency_ms=latency_ms,
            mode=self.mode,
        )

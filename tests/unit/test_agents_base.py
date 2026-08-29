"""Tests for the DeterministicAgent envelope: timing, telemetry, error capture."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from chakravyuh.agents.base import Agent, AgentContext, DeterministicAgent
from chakravyuh.schema.artifacts import AgentResult
from chakravyuh.telemetry import TelemetryBus, read_events


class _Echo(DeterministicAgent):
    name = "echo"

    def act(self, task: Any, ctx: AgentContext) -> Any:
        return {"seen": task, "round": ctx.round_id}


class _Boom(DeterministicAgent):
    name = "boom"

    def act(self, task: Any, ctx: AgentContext) -> Any:
        raise RuntimeError("kaboom")


def _ctx(tmp_path: Path, **kw: Any) -> AgentContext:
    bus = TelemetryBus(tmp_path / "events.jsonl", run_id="run_1")
    return AgentContext(run_id="run_1", round_id=2, telemetry=bus, workdir=tmp_path, **kw)


def test_run_returns_a_populated_agent_result(tmp_path: Path) -> None:
    result = _Echo().run("hello", _ctx(tmp_path))
    assert isinstance(result, AgentResult)
    assert result.agent == "echo"
    assert result.ok is True
    assert result.output == {"seen": "hello", "round": 2}
    assert result.mode == "deterministic"
    assert result.latency_ms >= 0.0


def test_telemetry_brackets_the_call_with_start_and_end(tmp_path: Path) -> None:
    result = _Echo().run(None, _ctx(tmp_path))
    kinds = [e.kind for e in result.events]
    assert kinds == ["agent_start", "agent_end"]
    assert result.events[-1].payload["ok"] is True
    assert read_events(tmp_path / "events.jsonl") == result.events


def test_a_failing_act_is_captured_not_raised(tmp_path: Path) -> None:
    result = _Boom().run(None, _ctx(tmp_path))
    assert result.ok is False
    assert result.output is None
    assert "kaboom" in result.events[-1].payload["error"]


def test_works_without_a_telemetry_bus() -> None:
    result = _Echo().run("x", AgentContext(run_id="r", round_id=0))
    assert result.ok is True
    assert result.events == []


def test_deterministic_agent_satisfies_the_agent_protocol() -> None:
    assert isinstance(_Echo(), Agent)


def test_context_derives_a_seeded_rng() -> None:
    a = AgentContext(seed=7, round_id=1)
    b = AgentContext(seed=7, round_id=1)
    assert a.rng.integers(0, 1_000_000) == b.rng.integers(0, 1_000_000)

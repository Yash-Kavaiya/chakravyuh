"""Cassette LLM agents: schema of outputs; kill-switch still ok via fallback."""

from __future__ import annotations

import inspect

import pytest

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.llm import tools as llm_tools
from chakravyuh.agents.llm.tools import spec_from_vector_tool
from chakravyuh.agents.registry import make_agent
from chakravyuh.agents.tasks import ArchitectTask, EvasionTask
from chakravyuh.schema.artifacts import EvasionResult, SimSpec
from chakravyuh.schema.genome import AttackVector, SignatureShift


def _vector() -> AttackVector:
    return AttackVector.model_validate(
        {
            "vector_id": "I1",
            "name": "collect",
            "taxonomy_ref": "A2.I1",
            "rail": "UPI",
            "channel": "COLLECT",
            "signature": {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=2.0, note="x"
                ).model_dump(),
            },
            "sim_params": {"base_rate": 0.1},
        }
    )


def test_scout_cassette_returns_attack_vectors() -> None:
    result = make_agent("scout", "llm").run(None, AgentContext())
    assert result.ok is True
    assert result.mode == "llm"
    assert result.output
    assert all(isinstance(v, AttackVector) for v in result.output)


def test_architect_cassette_calls_spec_from_vector() -> None:
    task = ArchitectTask(vector=_vector(), n_records=800)
    result = make_agent("scenario_architect", "llm").run(task, AgentContext())
    assert result.ok is True
    assert result.mode == "llm"
    assert isinstance(result.output, SimSpec)
    assert result.output.vector_id == "I1"
    assert result.output.n_records == 2500  # cassette chooses n_records


def test_evasion_cassette_returns_evasion_result() -> None:
    task = EvasionTask(model_dir=__import__("pathlib").Path("."))
    result = make_agent("evasion_agent", "llm").run(task, AgentContext())
    assert result.ok is True
    assert result.mode == "llm"
    assert isinstance(result.output, EvasionResult)


def test_kill_switch_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHAKRA_LLM_KILL_SWITCH", "1")
    result = make_agent("scout", "llm").run(None, AgentContext())
    assert result.ok is True
    assert result.mode == "deterministic"
    assert all(isinstance(v, AttackVector) for v in result.output)


def test_spec_tool_rejects_out_of_range_n() -> None:
    with pytest.raises(ValueError, match="n_records"):
        spec_from_vector_tool(_vector(), n_records=0, seed=1)
    with pytest.raises(ValueError, match="seed"):
        spec_from_vector_tool(_vector(), n_records=10, seed=-1)


def test_tools_module_has_no_genome_write() -> None:
    names = [n for n, _ in inspect.getmembers(llm_tools) if n.endswith("_tool")]
    assert "spec_from_vector_tool" in names
    assert not any("write" in n or "add_vector" in n or "genome" in n for n in names)

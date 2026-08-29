"""Tests for make_agent — the deterministic <-> LLM swap seam."""

from __future__ import annotations

import pytest

from chakravyuh.agents.base import Agent
from chakravyuh.agents.registry import AGENT_NAMES, LLM_CAPABLE, make_agent

_NON_LLM = [n for n in AGENT_NAMES if n not in LLM_CAPABLE]


def test_all_eleven_roles_are_registered() -> None:
    assert len(AGENT_NAMES) == 11
    assert set(AGENT_NAMES) >= {"scout", "trainer", "referee", "evasion_agent"}


@pytest.mark.parametrize("name", AGENT_NAMES)
def test_every_role_builds_a_deterministic_agent(name: str) -> None:
    agent = make_agent(name)
    assert isinstance(agent, Agent)
    assert agent.name == name
    assert agent.mode == "deterministic"


def test_unknown_agent_name_raises() -> None:
    with pytest.raises(KeyError, match="unknown agent"):
        make_agent("oracle")


@pytest.mark.parametrize("name", _NON_LLM)
def test_llm_mode_rejected_for_non_llm_roles(name: str) -> None:
    with pytest.raises(ValueError, match="no LLM implementation"):
        make_agent(name, "llm")


@pytest.mark.parametrize("name", sorted(LLM_CAPABLE))
def test_llm_mode_for_capable_roles_is_pending_phase_11(name: str) -> None:
    with pytest.raises(NotImplementedError, match="Phase 11"):
        make_agent(name, "llm")


def test_per_agent_mode_override_from_config() -> None:
    cfg = {"agents": {"scout": {"mode": "llm"}}}
    with pytest.raises(NotImplementedError, match="Phase 11"):
        make_agent("scout", config=cfg)
    # a role without an override still resolves deterministic
    assert make_agent("critic", config=cfg).mode == "deterministic"


def test_env_var_is_overridden_by_explicit_argument(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHAKRA_AGENT_MODE", "llm")
    assert make_agent("trainer", "deterministic").mode == "deterministic"

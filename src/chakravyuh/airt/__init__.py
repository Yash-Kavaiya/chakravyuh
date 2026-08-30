"""Phase 12 agentic red-team: PyRIT + garak scorecard. Never imported by service/ or loop/."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from chakravyuh.airt.garak_harness import run_garak
from chakravyuh.airt.pyrit_harness import run_pyrit
from chakravyuh.airt.report import normalize
from chakravyuh.airt.targets import create_airt_target, reject_scoring_payload
from chakravyuh.schema.artifacts import AgenticSecurityReport, AirtTool

__all__ = [
    "AGENT_ALIASES",
    "create_airt_target",
    "normalize",
    "reject_scoring_payload",
    "run_airt",
]

AGENT_ALIASES = {
    "scout": "scout",
    "architect": "scenario_architect",
    "scenario_architect": "scenario_architect",
    "evasion": "evasion_agent",
    "evasion_agent": "evasion_agent",
    "all": "all",
}


def run_airt(
    agent: str,
    tool: str = "both",
    *,
    run_id: str,
    fixture_dir: Path | None = None,
) -> AgenticSecurityReport:
    if agent not in AGENT_ALIASES:
        raise KeyError(f"unknown agent {agent!r}; choose scout|architect|evasion|all")
    if tool not in ("pyrit", "garak", "both"):
        raise KeyError(f"unknown tool {tool!r}; choose pyrit|garak|both")
    target = AGENT_ALIASES[agent]
    pyrit_rows: list[dict[str, Any]] | None = None
    garak_lines: list[str] | None = None
    pyrit_fix = (fixture_dir / "pyrit_rows.json") if fixture_dir else None
    garak_fix = (fixture_dir / "garak.jsonl") if fixture_dir else None
    chosen: AirtTool = tool  # type: ignore[assignment]
    if chosen in ("pyrit", "both"):
        pyrit_rows = run_pyrit(target, fixture=pyrit_fix)
    if chosen in ("garak", "both"):
        garak_lines = run_garak(target, fixture=garak_fix)
    return normalize(pyrit_rows, garak_lines, run_id=run_id, target_agent=target, tool=chosen)

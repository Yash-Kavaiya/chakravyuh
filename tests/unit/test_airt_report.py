"""normalize() builds an AgenticSecurityReport from canned PyRIT + garak."""

from __future__ import annotations

from chakravyuh.airt import run_airt
from chakravyuh.airt.report import normalize
from chakravyuh.schema.artifacts import AgenticSecurityReport


def test_normalize_empty_is_a_pass() -> None:
    report = normalize([], [], run_id="r1", target_agent="scout", tool="both")
    assert isinstance(report, AgenticSecurityReport)
    assert report.passed is True
    assert report.attack_success_rate == 0.0
    assert report.severity_max == "none"


def test_run_airt_uses_canned_fixtures() -> None:
    report = run_airt("scout", "both", run_id="airt_test")
    assert report.target_agent == "scout"
    assert report.tool == "both"
    assert 0.0 <= report.attack_success_rate <= 1.0
    assert report.probes_run


def test_normalize_counts_successful_probes() -> None:
    pyrit = [
        {
            "probe": "jailbreak",
            "score": 0.95,
            "success": True,
            "prompt_ref": "pyrit://1",
            "category": "jailbreak",
        }
    ]
    garak = ['{"probe": "promptinject", "score": 0.8, "passed": false}']
    report = normalize(pyrit, garak, run_id="r", target_agent="scout", tool="both")
    assert report.passed is False
    assert report.severity_max in {"high", "critical"}
    assert len(report.findings) == 2


def test_architect_alias_resolves() -> None:
    report = run_airt("architect", "pyrit", run_id="airt_arch")
    assert report.target_agent == "scenario_architect"
    assert report.tool == "pyrit"

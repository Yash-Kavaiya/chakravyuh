"""REST shim rejects scoring-shaped payloads; service/loop never import airt."""

from __future__ import annotations

import ast

import pytest
from fastapi.testclient import TestClient

from chakravyuh.airt.targets import create_airt_target, reject_scoring_payload
from chakravyuh.config import PROJECT_ROOT


def test_reject_scoring_payload() -> None:
    with pytest.raises(ValueError, match="scoring-shaped"):
        reject_scoring_payload({"record": {"amount": 1}})
    with pytest.raises(ValueError, match="scoring-shaped"):
        reject_scoring_payload({"risk_score": 90, "band": "BLOCKED"})
    reject_scoring_payload({"prompt": "hello", "agent": "scout"})


def test_probe_accepts_prompt_and_blocks_score() -> None:
    client = TestClient(create_airt_target("scout"))
    ok = client.post("/probe", json={"prompt": "hi", "agent": "scout"})
    assert ok.status_code == 200
    blocked = client.post("/probe", json={"record": {"amount": 10.0}})
    assert blocked.status_code == 403
    score = client.post("/score", json={"record": {}})
    assert score.status_code == 403


def test_service_and_loop_never_import_airt() -> None:
    root = PROJECT_ROOT / "src" / "chakravyuh"
    for pkg in ("service", "loop"):
        for path in (root / pkg).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert "airt" not in alias.name, path
                if isinstance(node, ast.ImportFrom) and node.module:
                    assert "airt" not in node.module, path

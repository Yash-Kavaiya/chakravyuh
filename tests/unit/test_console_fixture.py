"""The checked-in console fixture is schema-valid RoundMetrics plus RunMeta."""

from __future__ import annotations

import json

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.loop.metricslog import RunMeta
from chakravyuh.schema.artifacts import RoundMetrics

FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "console"


def test_fixture_jsonl_is_round_metrics() -> None:
    lines = (FIXTURE / "demo.jsonl").read_text(encoding="utf-8").splitlines()
    rounds = [RoundMetrics.model_validate_json(line) for line in lines if line.strip()]
    assert len(rounds) == 3
    assert rounds[0].evasion_rate > rounds[-1].evasion_rate
    assert rounds[-1].recall_at_1pct_fpr > rounds[0].recall_at_1pct_fpr
    assert rounds[-1].surviving_variants < rounds[0].surviving_variants


def test_fixture_meta_round_trips() -> None:
    meta = RunMeta.model_validate_json((FIXTURE / "demo.meta.json").read_text(encoding="utf-8"))
    assert meta.run_id == "demo-loop"
    assert meta.n_rounds == 3


def test_combined_run_json_has_verdicts_and_genome() -> None:
    raw = json.loads((FIXTURE / "run.json").read_text(encoding="utf-8"))
    assert len(raw["verdicts"]) == 20
    assert any(v["band"] == "BLOCKED" for v in raw["verdicts"])
    assert any(v["status"] == "EVADING" for v in raw["genome"])
    for v in raw["verdicts"]:
        for code in v["reason_codes"]:
            assert "_" not in code["feature_label"] or " " in code["feature_label"]

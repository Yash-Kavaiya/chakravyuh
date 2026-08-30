"""Tests for the closed-loop metrics log and its meta sidecar."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from chakravyuh.loop.metricslog import MetricsLog, RunMeta, read_meta, read_metrics
from chakravyuh.schema.artifacts import RoundMetrics


def _round(run_id: str, round_id: int, *, recall: float) -> RoundMetrics:
    return RoundMetrics(
        run_id=run_id,
        round_id=round_id,
        timestamp=dt.datetime(2026, 1, 1, round_id, tzinfo=dt.UTC),
        detector_version=f"det_r{round_id:03d}",
        genome_version=round_id + 1,
        pr_auc=0.4,
        recall_at_1pct_fpr=recall,
        recall_at_0p1pct_fpr=recall / 2,
        per_class_recall={"I1": recall},
        fpr_actual=0.01,
        p50_latency_ms=5.0,
        p99_latency_ms=20.0,
        evasion_rate=0.3 - 0.1 * round_id,
        surviving_variants=3 - round_id,
        fidelity_pass_rate=1.0,
        focus_next=["I1"],
    )


def test_append_writes_one_jsonl_line_per_round(tmp_path: Path) -> None:
    log = MetricsLog(tmp_path / "demo.jsonl")
    log.append(_round("demo", 0, recall=0.2))
    log.append(_round("demo", 1, recall=0.5))

    rounds = read_metrics(log.path)
    assert [r.round_id for r in rounds] == [0, 1]
    assert rounds[1].recall_at_1pct_fpr == 0.5
    assert all(isinstance(r, RoundMetrics) for r in rounds)


def test_meta_sidecar_round_trips(tmp_path: Path) -> None:
    log = MetricsLog(tmp_path / "demo.jsonl")
    meta = RunMeta(
        run_id="demo",
        git_sha="abc1234",
        config_hash="deadbeef",
        seed=42,
        n_rounds=3,
        dataset_rows=1000,
        agent_modes={"scout": "deterministic"},
        created_at=dt.datetime(2026, 1, 1, tzinfo=dt.UTC),
    )
    log.write_meta(meta)

    assert log.meta_path == tmp_path / "demo.meta.json"
    assert read_meta(log.meta_path) == meta


def test_two_identical_runs_produce_byte_identical_logs(tmp_path: Path) -> None:
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    for path in (a, b):
        log = MetricsLog(path)
        log.append(_round("run", 0, recall=0.2))
        log.append(_round("run", 1, recall=0.45))
    assert a.read_bytes() == b.read_bytes()

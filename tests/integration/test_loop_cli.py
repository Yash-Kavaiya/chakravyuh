"""`chakra loop run` + `chakra verify` end to end on fixture-scale data."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from chakravyuh.cli import app
from chakravyuh.config import PROJECT_ROOT
from chakravyuh.loop.metricslog import read_meta, read_metrics

pytestmark = pytest.mark.slow

runner = CliRunner()


@pytest.fixture
def prepared(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    data_dir, artifacts_dir = tmp_path / "data", tmp_path / "artifacts"
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(data_dir))
    monkeypatch.setenv("CHAKRA_ARTIFACTS_DIR", str(artifacts_dir))
    fixtures = data_dir / "fixtures"
    fixtures.mkdir(parents=True)
    for name in ("ieee_cis_sample.csv", "ulb_sample.csv"):
        shutil.copy(PROJECT_ROOT / "data" / "fixtures" / name, fixtures / name)
    assert runner.invoke(app, ["data", "prepare", "--from-fixtures"]).exit_code == 0
    assert runner.invoke(app, ["genome", "seed"]).exit_code == 0
    return data_dir, artifacts_dir


def test_loop_run_writes_a_two_round_log_then_verify_reads_it(prepared: tuple[Path, Path]) -> None:
    _, artifacts_dir = prepared
    out_dir = artifacts_dir / "runs" / "demo"

    run = runner.invoke(
        app, ["loop", "run", "--rounds", "2", "--out", str(out_dir), "--seed", "7"]
    )
    assert run.exit_code == 0, run.output

    rounds = read_metrics(out_dir / "demo.jsonl")
    assert len(rounds) == 2
    assert (out_dir / "demo.events.jsonl").exists()
    assert len(list((out_dir / "snapshots").glob("round_*.json"))) == 2

    meta = read_meta(out_dir / "demo.meta.json")
    assert meta.run_id == "demo"
    assert meta.n_rounds == 2
    assert meta.seed == 7

    verify = runner.invoke(app, ["verify", str(out_dir)])
    assert verify.exit_code in (0, 1)  # a 2-round demo may not show the full trajectory
    assert "recall@1%FPR" in verify.output


def test_loop_run_needs_a_seeded_genome(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("CHAKRA_ARTIFACTS_DIR", str(tmp_path / "artifacts"))
    (tmp_path / "data" / "interim").mkdir(parents=True)
    result = runner.invoke(app, ["loop", "run", "--rounds", "1"])
    assert result.exit_code != 0

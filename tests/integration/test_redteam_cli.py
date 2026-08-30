"""`chakra redteam` end to end against fixture-scale data."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from chakravyuh.cli import app
from chakravyuh.config import PROJECT_ROOT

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


def test_redteam_trains_a_model_and_writes_an_evasion_report(prepared: tuple[Path, Path]) -> None:
    _, artifacts_dir = prepared
    result = runner.invoke(app, ["redteam", "--vector", "I1", "--n", "400", "--round", "1"])
    assert result.exit_code == 0, result.output
    assert "evasion_rate=" in result.output

    report = json.loads((artifacts_dir / "redteam" / "evasion_r001.json").read_text())
    assert report["round_id"] == 1
    assert 0.0 <= report["evasion_rate"] <= 1.0


def test_redteam_rejects_a_mesh_vector(prepared: tuple[Path, Path]) -> None:
    result = runner.invoke(app, ["redteam", "--vector", "X5-MESH"])
    assert result.exit_code != 0
    assert "MESH" in result.output

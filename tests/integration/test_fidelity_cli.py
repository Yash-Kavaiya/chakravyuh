"""`chakra fidelity --batch <id>` end to end against fixture-scale real data."""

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
    data_dir = tmp_path / "data"
    artifacts_dir = tmp_path / "artifacts"
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(data_dir))
    monkeypatch.setenv("CHAKRA_ARTIFACTS_DIR", str(artifacts_dir))

    fixtures = data_dir / "fixtures"
    fixtures.mkdir(parents=True)
    for name in ("ieee_cis_sample.csv", "ulb_sample.csv"):
        shutil.copy(PROJECT_ROOT / "data" / "fixtures" / name, fixtures / name)

    assert runner.invoke(app, ["data", "prepare", "--from-fixtures"]).exit_code == 0
    assert runner.invoke(app, ["genome", "seed"]).exit_code == 0
    gen = runner.invoke(app, ["generate", "--vector", "I1", "--n", "600", "--seed", "3"])
    assert gen.exit_code == 0, gen.output
    return data_dir, artifacts_dir


def test_fidelity_writes_a_report_and_stamps_the_manifest(prepared: tuple[Path, Path]) -> None:
    data_dir, artifacts_dir = prepared
    (batch_dir,) = list((data_dir / "synthetic").iterdir())

    result = runner.invoke(app, ["fidelity", "--batch", batch_dir.name])
    assert result.exit_code in (0, 1)  # PASS or FAIL, both are valid gate outcomes
    assert result.output.startswith("fid_")

    reports = list((artifacts_dir / "fidelity").glob("*.json"))
    assert len(reports) == 1

    manifest = json.loads((batch_dir / "manifest.json").read_text())
    assert manifest["status"] in ("PASSED", "FAILED")
    assert manifest["fidelity_report_id"] == reports[0].stem


def test_fidelity_rejects_an_unknown_batch(prepared: tuple[Path, Path]) -> None:
    result = runner.invoke(app, ["fidelity", "--batch", "b_does_not_exist"])
    assert result.exit_code != 0

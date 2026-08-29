"""`chakra generate` — seed the genome, then synthesise a batch for one vector."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from typer.testing import CliRunner

from chakravyuh.cli import app
from chakravyuh.schema.records import validate_records

runner = CliRunner()


@pytest.fixture
def seeded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("CHAKRA_ARTIFACTS_DIR", str(tmp_path / "artifacts"))
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(tmp_path / "data"))
    assert runner.invoke(app, ["genome", "seed"]).exit_code == 0
    return tmp_path


def test_generate_writes_a_schema_valid_batch(seeded: Path) -> None:
    result = runner.invoke(app, ["generate", "--vector", "I1", "--n", "400", "--seed", "5"])
    assert result.exit_code == 0, result.output

    batch_dir = seeded / "data" / "synthetic"
    folders = list(batch_dir.iterdir())
    assert len(folders) == 1
    records = pd.read_parquet(folders[0] / "records.parquet")
    assert (folders[0] / "manifest.json").exists()

    validate_records(records)
    assert len(records) == 400
    assert (records["label"] == "FRAUD").any()
    assert "I1" in result.output


def test_generate_rejects_an_unknown_vector(seeded: Path) -> None:
    result = runner.invoke(app, ["generate", "--vector", "NOPE"])
    assert result.exit_code != 0


def test_generate_refuses_a_mesh_vector(seeded: Path) -> None:
    result = runner.invoke(app, ["generate", "--vector", "X5-MESH", "--n", "100"])
    assert result.exit_code != 0
    assert "MESH" in result.output


def test_generate_is_deterministic_for_a_seed(seeded: Path) -> None:
    a = runner.invoke(app, ["generate", "--vector", "I6", "--n", "300", "--seed", "9"])
    b = runner.invoke(app, ["generate", "--vector", "I6", "--n", "300", "--seed", "9"])
    assert a.exit_code == 0 and b.exit_code == 0
    batch_dir = seeded / "data" / "synthetic"
    (folder,) = list(batch_dir.iterdir())
    # both runs target the same deterministic batch_id / folder
    assert "s9" in folder.name

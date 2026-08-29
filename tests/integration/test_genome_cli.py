"""`chakra genome seed | list | show` against a temporary genome DB."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from chakravyuh.cli import app

runner = CliRunner()


@pytest.fixture
def artifacts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("CHAKRA_ARTIFACTS_DIR", str(tmp_path))
    return tmp_path


def test_seed_creates_the_registry_with_the_full_taxonomy(artifacts: Path) -> None:
    result = runner.invoke(app, ["genome", "seed"])
    assert result.exit_code == 0, result.output
    assert "30" in result.output or "31" in result.output or "32" in result.output
    assert (artifacts / "genome" / "genome.duckdb").exists()


def test_seed_refuses_to_overwrite_without_force(artifacts: Path) -> None:
    assert runner.invoke(app, ["genome", "seed"]).exit_code == 0
    second = runner.invoke(app, ["genome", "seed"])
    assert second.exit_code != 0
    assert runner.invoke(app, ["genome", "seed", "--force"]).exit_code == 0


def test_list_shows_seeded_vectors_and_filters_by_rail(artifacts: Path) -> None:
    runner.invoke(app, ["genome", "seed"])

    listing = runner.invoke(app, ["genome", "list"])
    assert listing.exit_code == 0
    assert "I1" in listing.output
    assert "G1" in listing.output

    upi_only = runner.invoke(app, ["genome", "list", "--rail", "UPI"])
    assert upi_only.exit_code == 0
    assert "G1" not in upi_only.output


def test_list_before_seed_is_a_friendly_error(artifacts: Path) -> None:
    result = runner.invoke(app, ["genome", "list"])
    assert result.exit_code != 0
    assert "seed" in result.output.lower()


def test_show_renders_one_vector_with_its_signature(artifacts: Path) -> None:
    runner.invoke(app, ["genome", "seed"])
    result = runner.invoke(app, ["genome", "show", "I3"])
    assert result.exit_code == 0
    assert "Mule" in result.output
    assert "beneficiary_fanin_24h" in result.output


def test_show_unknown_vector_exits_nonzero(artifacts: Path) -> None:
    runner.invoke(app, ["genome", "seed"])
    result = runner.invoke(app, ["genome", "show", "NOPE"])
    assert result.exit_code != 0

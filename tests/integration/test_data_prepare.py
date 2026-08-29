"""End-to-end: committed fixtures -> unified.parquet, offline."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
from typer.testing import CliRunner

from chakravyuh.cli import app
from chakravyuh.config import PROJECT_ROOT, Settings
from chakravyuh.data.prepare import prepare_from_fixtures
from chakravyuh.schema.records import CANONICAL_COLUMNS, validate_records

_FIXTURES = ("ieee_cis_sample.csv", "ulb_sample.csv", "paysim_sample.csv")


def _seed_data_dir(tmp_path: Path) -> Path:
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    for name in _FIXTURES:
        shutil.copy(PROJECT_ROOT / "data" / "fixtures" / name, fixtures / name)
    return tmp_path


def test_prepare_from_fixtures_writes_a_valid_unified_parquet(tmp_path: Path) -> None:
    settings = Settings(data_dir=_seed_data_dir(tmp_path))

    out = prepare_from_fixtures(settings)

    assert out == tmp_path / "interim" / "unified.parquet"
    unified = pd.read_parquet(out)
    validate_records(unified)
    assert list(unified.columns[: len(CANONICAL_COLUMNS)]) == CANONICAL_COLUMNS
    assert unified["timestamp"].is_monotonic_increasing
    assert set(unified["source"]) == {"ieee_cis", "ulb"}  # DEFAULT_SOURCES, paysim opt-in
    assert unified["txn_id"].is_unique


def test_prepare_from_fixtures_can_include_paysim(tmp_path: Path) -> None:
    settings = Settings(data_dir=_seed_data_dir(tmp_path))
    out = prepare_from_fixtures(settings, ("ieee_cis", "ulb", "paysim"))
    unified = pd.read_parquet(out)
    assert set(unified["source"]) == {"ieee_cis", "ulb", "paysim"}
    # PaySim's balance columns must not have come along.
    assert not any("balance" in c.lower() for c in unified.columns)


def test_cli_data_prepare_from_fixtures(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    _seed_data_dir(tmp_path)
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(tmp_path))

    result = CliRunner().invoke(app, ["data", "prepare", "--from-fixtures"])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "interim" / "unified.parquet").exists()

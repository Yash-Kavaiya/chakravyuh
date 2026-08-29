"""Tests for layered settings: default YAML -> profile YAML -> CHAKRA_* env."""

from __future__ import annotations

from pathlib import Path

import pytest

from chakravyuh.config import Settings, load_settings


@pytest.fixture
def configs_dir(tmp_path: Path) -> Path:
    d = tmp_path / "configs"
    d.mkdir()
    (d / "default.yaml").write_text(
        "seed: 42\nlog_level: INFO\nfpr_budget: 0.01\ndata_dir: data\nartifacts_dir: artifacts\n"
    )
    (d / "demo.yaml").write_text("seed: 5\nlog_level: DEBUG\n")
    return d


def test_loads_defaults_from_yaml(configs_dir: Path) -> None:
    s = load_settings(configs_dir=configs_dir, env={})
    assert s.seed == 42
    assert s.log_level == "INFO"
    assert s.fpr_budget == pytest.approx(0.01)


def test_profile_yaml_overrides_default(configs_dir: Path) -> None:
    s = load_settings("demo", configs_dir=configs_dir, env={})
    assert s.seed == 5
    assert s.log_level == "DEBUG"
    assert s.fpr_budget == pytest.approx(0.01)  # untouched by the profile


def test_env_var_overrides_yaml_and_is_coerced(configs_dir: Path) -> None:
    s = load_settings("demo", configs_dir=configs_dir, env={"CHAKRA_SEED": "7"})
    assert s.seed == 7
    assert isinstance(s.seed, int)


def test_unknown_env_vars_are_ignored(configs_dir: Path) -> None:
    s = load_settings(configs_dir=configs_dir, env={"CHAKRA_NONSENSE": "x", "PATH": "/bin"})
    assert s.seed == 42


def test_missing_profile_is_an_error(configs_dir: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_settings("ghost", configs_dir=configs_dir, env={})


def test_settings_has_derived_paths(configs_dir: Path) -> None:
    s = load_settings(configs_dir=configs_dir, env={})
    assert s.runs_dir == s.artifacts_dir / "runs"
    assert s.genome_db.suffix == ".duckdb"


def test_defaults_stand_alone_without_any_yaml(tmp_path: Path) -> None:
    empty = tmp_path / "configs"
    empty.mkdir()
    (empty / "default.yaml").write_text("{}\n")
    s = load_settings(configs_dir=empty, env={})
    assert isinstance(s, Settings)
    assert s.seed == 42

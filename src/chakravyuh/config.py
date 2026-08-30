"""Layered configuration: ``configs/default.yaml`` -> optional profile YAML -> ``CHAKRA_*`` env.

Every component takes a :class:`Settings` rather than reading the environment itself,
so tests can construct one explicitly and stay hermetic.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, computed_field

__all__ = ["PROJECT_ROOT", "Settings", "load_settings"]

PROJECT_ROOT = Path(__file__).resolve().parents[2]

_ENV_PREFIX = "CHAKRA_"


class Settings(BaseModel):
    """Resolved runtime settings."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    seed: int = 42
    log_level: str = "INFO"
    fpr_budget: float = 0.01

    data_dir: Path = Path("data")
    artifacts_dir: Path = Path("artifacts")
    configs_dir: Path = Path("configs")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def runs_dir(self) -> Path:
        return self.artifacts_dir / "runs"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def models_dir(self) -> Path:
        return self.artifacts_dir / "models"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def fixtures_dir(self) -> Path:
        return self.data_dir / "fixtures"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def genome_db(self) -> Path:
        return self.artifacts_dir / "genome" / "genome.duckdb"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    loaded = yaml.safe_load(path.read_text()) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"{path} must contain a mapping, got {type(loaded).__name__}")
    return loaded


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _env_overrides(env: Mapping[str, str]) -> dict[str, str]:
    known = set(Settings.model_fields)
    out: dict[str, str] = {}
    for raw_key, value in env.items():
        if not raw_key.startswith(_ENV_PREFIX):
            continue
        field = raw_key[len(_ENV_PREFIX) :].lower()
        if field in known:
            out[field] = value
    return out


def load_settings(
    profile: str | None = None,
    *,
    configs_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> Settings:
    """Build :class:`Settings` from the default YAML, an optional profile, then env vars.

    Parameters
    ----------
    profile:
        Name of a ``configs/<profile>.yaml`` merged on top of ``default.yaml``.
    configs_dir:
        Override the config directory (defaults to ``<project root>/configs``).
    env:
        Environment mapping to read ``CHAKRA_*`` overrides from; defaults to
        ``os.environ``. Pass ``{}`` in tests to ignore the ambient environment.
    """

    environ = os.environ if env is None else env
    cfg_dir = configs_dir
    if cfg_dir is None:
        candidates = []
        env_cfg = environ.get("CHAKRA_CONFIGS_DIR")
        if env_cfg:
            candidates.append(Path(env_cfg))
        candidates.extend((Path("/app/configs"), Path.cwd() / "configs", PROJECT_ROOT / "configs"))
        cfg_dir = next((c for c in candidates if (c / "default.yaml").is_file()), candidates[-1])
    data = _read_yaml(cfg_dir / "default.yaml")
    if profile is not None:
        data = _deep_merge(data, _read_yaml(cfg_dir / f"{profile}.yaml"))
    data = _deep_merge(data, _env_overrides(environ))
    return Settings.model_validate(data)

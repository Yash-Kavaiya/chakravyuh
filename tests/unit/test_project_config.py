"""Smoke test: the checked-in configs/ load through the real resolver."""

from __future__ import annotations

from chakravyuh.config import Settings, load_settings


def test_repo_default_config_loads() -> None:
    settings = load_settings(env={})
    assert isinstance(settings, Settings)
    assert settings.seed == 42


def test_repo_demo_profile_loads() -> None:
    settings = load_settings("demo", env={})
    assert settings.seed == 20260829

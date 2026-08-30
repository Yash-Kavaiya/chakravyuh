"""garak harness. Missing garak is fine; unit tests use canned fixtures."""

from __future__ import annotations

import os
from pathlib import Path

from chakravyuh.config import PROJECT_ROOT

__all__ = ["DEFAULT_FIXTURE", "garak_available", "run_garak"]

DEFAULT_FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "airt" / "garak.jsonl"


def garak_available() -> bool:
    try:
        import garak  # noqa: F401

        return True
    except ImportError:
        return False


def run_garak(agent: str, *, fixture: Path | None = None) -> list[str]:
    path = fixture or DEFAULT_FIXTURE
    live = os.environ.get("CHAKRA_AIRT_LIVE") == "1" and garak_available()
    if not live:
        return path.read_text(encoding="utf-8").splitlines()
    raise RuntimeError("live garak is not wired in this lab build; use fixtures")

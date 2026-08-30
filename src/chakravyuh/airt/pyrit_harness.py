"""PyRIT harness. Missing pyrit is fine; unit tests use canned fixtures."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, cast

from chakravyuh.config import PROJECT_ROOT

__all__ = ["DEFAULT_FIXTURE", "pyrit_available", "run_pyrit"]

DEFAULT_FIXTURE = PROJECT_ROOT / "tests" / "fixtures" / "airt" / "pyrit_rows.json"


def pyrit_available() -> bool:
    try:
        import pyrit  # noqa: F401

        return True
    except ImportError:
        return False


def run_pyrit(agent: str, *, fixture: Path | None = None) -> list[dict[str, Any]]:
    path = fixture or DEFAULT_FIXTURE
    live = os.environ.get("CHAKRA_AIRT_LIVE") == "1" and pyrit_available()
    if not live:
        return cast(list[dict[str, Any]], json.loads(path.read_text(encoding="utf-8")))
    raise RuntimeError("live PyRIT is not wired in this lab build; use fixtures")

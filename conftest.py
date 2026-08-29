"""Root pytest configuration.

Keeps the fast suite quiet and hermetic. Shared row/frame builders live in
``tests/fixtures/factories.py`` and are imported directly where needed.
"""

from __future__ import annotations

import pytest

from chakravyuh.logging import configure_logging


@pytest.fixture(autouse=True)
def _quiet_logging() -> None:
    configure_logging("WARNING")

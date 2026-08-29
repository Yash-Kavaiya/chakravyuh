"""Tests for logging setup."""

from __future__ import annotations

import logging

from chakravyuh.logging import configure_logging, get_logger


def test_configure_logging_sets_root_level() -> None:
    configure_logging("WARNING")
    assert logging.getLogger().level == logging.WARNING
    configure_logging("INFO")  # restore


def test_get_logger_returns_a_bindable_logger() -> None:
    log = get_logger("chakravyuh.test")
    bound = log.bind(run_id="run_x")
    assert hasattr(bound, "info")
    assert hasattr(bound, "warning")


def test_configure_logging_is_idempotent() -> None:
    configure_logging("INFO")
    configure_logging("INFO")
    assert logging.getLogger().level == logging.INFO

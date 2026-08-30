"""risk_band is band_for — style.md section 2.2 stops, shared with the TS console."""

from __future__ import annotations

from chakravyuh.console import risk_band
from chakravyuh.service.contracts import band_for

STOPS: list[tuple[int, str]] = [
    (0, "CLEARED"),
    (19, "CLEARED"),
    (20, "LOW"),
    (39, "LOW"),
    (40, "REVIEW"),
    (59, "REVIEW"),
    (60, "ELEVATED"),
    (74, "ELEVATED"),
    (75, "HIGH"),
    (89, "HIGH"),
    (90, "BLOCKED"),
    (100, "BLOCKED"),
]


def test_risk_band_is_band_for() -> None:
    assert risk_band is band_for


def test_style_md_stops() -> None:
    for score, band in STOPS:
        assert band_for(score) == band

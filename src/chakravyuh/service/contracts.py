"""The `POST /score` request/response contract — the runtime's public surface."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from chakravyuh.schema.artifacts import ReasonCode

__all__ = ["Band", "ScoreRequest", "ScoreResponse", "band_for"]

Band = Literal["CLEARED", "LOW", "REVIEW", "ELEVATED", "HIGH", "BLOCKED"]

#: risk-score lower bound -> band, from style.md §2.2.
_BANDS: tuple[tuple[int, Band], ...] = (
    (90, "BLOCKED"),
    (75, "HIGH"),
    (60, "ELEVATED"),
    (40, "REVIEW"),
    (20, "LOW"),
    (0, "CLEARED"),
)


def band_for(risk_score: int) -> Band:
    for lower, band in _BANDS:
        if risk_score >= lower:
            return band
    return "CLEARED"  # pragma: no cover - risk_score is clipped to [0, 100]


class ScoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record: dict[str, Any]


class ScoreResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_score: int = Field(ge=0, le=100)
    band: Band
    threshold: float = Field(ge=0.0, le=1.0)
    flagged: bool
    reason_codes: list[ReasonCode]
    model_version: str
    latency_ms: float = Field(ge=0.0)

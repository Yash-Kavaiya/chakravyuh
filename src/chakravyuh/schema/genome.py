"""Attack Genome models — the versioned shared state every loop phase reads and writes.

The store (DuckDB CRUD, versioning, snapshots) lands in ``chakravyuh.genome`` in a
later phase; this module owns only the row shape and the "Grounder" rule: a
rail-targeting vector's signature may only reference real schema columns.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from chakravyuh.schema.enums import Amplifier, Channel, GenomeStatus, GenomeTarget, Rail
from chakravyuh.schema.records import CANONICAL_COLUMNS

__all__ = ["AttackVector", "Direction", "RecallPoint", "SignatureShift"]

Direction = Literal["increase", "decrease", "categorical", "structural"]


class SignatureShift(BaseModel):
    """One data-observable change an attack makes to a named schema field."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    field: str
    direction: Direction
    magnitude: float | str
    note: str

    @field_validator("field")
    @classmethod
    def _field_is_a_canonical_column(cls, value: str) -> str:
        if value not in CANONICAL_COLUMNS:
            raise ValueError(f"{value!r} is not a canonical schema column")
        return value


class RecallPoint(BaseModel):
    """Detector recall for one vector, measured at the end of a round."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    round_id: int = Field(ge=0)
    recall_at_fpr: float = Field(ge=0.0, le=1.0)
    fpr: float = Field(ge=0.0, le=1.0)


class AttackVector(BaseModel):
    """A single row of the Attack Genome."""

    model_config = ConfigDict(extra="forbid")

    vector_id: str
    name: str
    taxonomy_ref: str
    rail: Rail
    channel: Channel
    amplifier: Amplifier | None = None
    target: GenomeTarget = GenomeTarget.RAIL

    signature: dict[str, SignatureShift] = Field(default_factory=dict)
    sim_params: dict[str, Any] = Field(default_factory=dict)

    status: GenomeStatus = GenomeStatus.SEEDED
    current_recall: float | None = Field(default=None, ge=0.0, le=1.0)

    novelty: float = Field(default=0.0, ge=0.0, le=1.0)
    plausibility: float = Field(default=0.0, ge=0.0, le=1.0)
    impact: float = Field(default=0.0, ge=0.0, le=1.0)
    rank: float = 0.0

    speculative: bool = False
    created_round: int = Field(default=0, ge=0)
    updated_round: int = Field(default=0, ge=0)
    version: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def _ground_signature_against_schema(self) -> AttackVector:
        if self.target is GenomeTarget.RAIL:
            for key, shift in self.signature.items():
                if shift.field not in CANONICAL_COLUMNS:
                    raise ValueError(
                        f"signature[{key!r}] references {shift.field!r}, "
                        "not a canonical schema column"
                    )
        return self

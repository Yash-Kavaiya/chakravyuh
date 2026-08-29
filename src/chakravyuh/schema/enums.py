"""Enumerations used throughout chakravyuh.

All are :class:`~enum.StrEnum` so they round-trip cleanly through pandas columns,
JSON, and DuckDB without custom encoders.
"""

from __future__ import annotations

from enum import StrEnum

__all__ = [
    "Amplifier",
    "AttackClass",
    "AuthType",
    "Channel",
    "GenomeStatus",
    "GenomeTarget",
    "Label",
    "Rail",
    "StrEnum",
    "can_transition",
]


class Rail(StrEnum):
    """Payment rail the transaction traverses."""

    UPI = "UPI"
    IMPS = "IMPS"
    NEFT = "NEFT"
    RTGS = "RTGS"
    CARD = "CARD"
    AEPS = "AEPS"


class Channel(StrEnum):
    """Initiation channel within a rail."""

    COLLECT = "COLLECT"
    INTENT = "INTENT"
    QR = "QR"
    MANDATE = "MANDATE"
    CNP = "CNP"
    POS = "POS"


class AuthType(StrEnum):
    """Authentication factor presented for the transaction."""

    PIN = "PIN"
    OTP = "OTP"
    BIOMETRIC = "BIOMETRIC"
    FRICTIONLESS = "FRICTIONLESS"


class Label(StrEnum):
    """Ground-truth label for a transaction record."""

    FRAUD = "FRAUD"
    LEGIT = "LEGIT"


class AttackClass(StrEnum):
    """Attack taxonomy identifier (PRD Part A).

    India rails ``I1`` to ``I9``, global card rails ``G1`` to ``G8``, agentic-AI
    amplifiers ``X1`` to ``X7``. ``NONE`` for legitimate rows; ``UNKNOWN`` for a
    real dataset's fraud whose typology is not labelled.
    """

    I1 = "I1"
    I2 = "I2"
    I3 = "I3"
    I4 = "I4"
    I5 = "I5"
    I6 = "I6"
    I7 = "I7"
    I8 = "I8"
    I9 = "I9"
    G1 = "G1"
    G2 = "G2"
    G3 = "G3"
    G4 = "G4"
    G5 = "G5"
    G6 = "G6"
    G7 = "G7"
    G8 = "G8"
    X1 = "X1"
    X2 = "X2"
    X3 = "X3"
    X4 = "X4"
    X5 = "X5"
    X6 = "X6"
    X7 = "X7"
    NONE = "NONE"
    UNKNOWN = "UNKNOWN"


class Amplifier(StrEnum):
    """Agentic-AI amplifier (PRD A.4) attached to a Genome vector."""

    X1 = "X1"
    X2 = "X2"
    X3 = "X3"
    X4 = "X4"
    X5 = "X5"
    X6 = "X6"
    X7 = "X7"


class GenomeStatus(StrEnum):
    """Lifecycle state of an Attack Genome vector.

    ``SEEDED`` -> ``SIMULATED`` -> ``DEFENDED`` -> ``EVADING`` -> ``DEFENDED`` …
    """

    SEEDED = "SEEDED"
    SIMULATED = "SIMULATED"
    DEFENDED = "DEFENDED"
    EVADING = "EVADING"


class GenomeTarget(StrEnum):
    """What a Genome vector attacks.

    ``RAIL`` vectors drive the tabular generator. ``MESH`` vectors are attacks on
    chakravyuh's own agent layer (PRD X4/X5) — informational, consumed by the
    agentic red-team phase only, never fed to tabular training.
    """

    RAIL = "RAIL"
    MESH = "MESH"


_LEGAL_TRANSITIONS: dict[GenomeStatus, frozenset[GenomeStatus]] = {
    GenomeStatus.SEEDED: frozenset({GenomeStatus.SIMULATED}),
    GenomeStatus.SIMULATED: frozenset({GenomeStatus.DEFENDED}),
    GenomeStatus.DEFENDED: frozenset({GenomeStatus.EVADING}),
    GenomeStatus.EVADING: frozenset({GenomeStatus.DEFENDED}),
}


def can_transition(current: GenomeStatus, target: GenomeStatus) -> bool:
    """Return whether ``current -> target`` is a legal Genome status change."""

    return target in _LEGAL_TRANSITIONS.get(current, frozenset())

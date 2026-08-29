"""Derived views over the Attack Genome: the ranked backlog, recall trajectory,
and the lifecycle-transition helpers the loop's Referee leans on.

Pure functions plus thin store writes — no SQL of their own beyond what
:class:`GenomeStore` exposes.
"""

from __future__ import annotations

from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.enums import GenomeStatus, GenomeTarget
from chakravyuh.schema.genome import AttackVector

__all__ = [
    "advance",
    "focus_vectors",
    "next_status",
    "priority",
    "ranked_backlog",
    "recall_delta",
    "refresh_ranks",
]

_MIN_RECALL_POINTS = 2

_STATUS_BOOST: dict[GenomeStatus, float] = {
    GenomeStatus.SEEDED: 0.15,
    GenomeStatus.SIMULATED: 0.10,
    GenomeStatus.DEFENDED: 0.00,
    GenomeStatus.EVADING: 0.30,
}

_NEXT_STATUS: dict[GenomeStatus, GenomeStatus] = {
    GenomeStatus.SEEDED: GenomeStatus.SIMULATED,
    GenomeStatus.SIMULATED: GenomeStatus.DEFENDED,
    GenomeStatus.DEFENDED: GenomeStatus.EVADING,
    GenomeStatus.EVADING: GenomeStatus.DEFENDED,
}


def priority(vector: AttackVector) -> float:
    """Backlog priority — intrinsic threat, unmet detection, and lifecycle urgency.

    An unmeasured vector (`current_recall is None`) is treated as fully unmet.
    """

    intrinsic = 0.4 * vector.impact + 0.3 * vector.plausibility + 0.3 * vector.novelty
    recall_gap = 1.0 - (vector.current_recall if vector.current_recall is not None else 0.0)
    return round(0.5 * intrinsic + 0.4 * recall_gap + _STATUS_BOOST[vector.status], 6)


def ranked_backlog(
    store: GenomeStore, *, limit: int | None = None, include_mesh: bool = False
) -> list[AttackVector]:
    """Vectors ordered by :func:`priority` (desc), MESH excluded unless asked."""

    vectors = [v for v in store.list_vectors() if include_mesh or v.target is GenomeTarget.RAIL]
    vectors.sort(key=lambda v: (-priority(v), v.vector_id))
    return vectors[:limit] if limit is not None else vectors


def refresh_ranks(store: GenomeStore) -> None:
    """Persist the current :func:`priority` of every vector into its ``rank``."""

    for vector in store.list_vectors():
        store.set_rank(vector.vector_id, priority(vector))


def focus_vectors(store: GenomeStore, k: int) -> list[str]:
    """The ``k`` highest-priority RAIL vector ids — the loop's next-round targets."""

    return [v.vector_id for v in ranked_backlog(store, limit=k)]


def recall_delta(store: GenomeStore, vector_id: str) -> float | None:
    """Last recorded recall minus the first — ``None`` with fewer than two points."""

    history = store.recall_history(vector_id)
    if len(history) < _MIN_RECALL_POINTS:
        return None
    return history[-1].recall_at_fpr - history[0].recall_at_fpr


def next_status(current: GenomeStatus) -> GenomeStatus | None:
    """The status a vector moves to when its current phase completes."""

    return _NEXT_STATUS.get(current)


def advance(store: GenomeStore, vector_id: str, round_id: int) -> None:
    """Move ``vector_id`` to its next lifecycle status for ``round_id``."""

    target = next_status(store.get(vector_id).status)
    if target is None:  # pragma: no cover - lifecycle map is total
        raise ValueError(f"no successor status for {vector_id!r}")
    store.update_status(vector_id, target, round_id)

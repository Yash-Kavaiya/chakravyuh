"""Derive a :class:`SimSpec` from an Attack Genome vector.

This is the deterministic Scenario Architect: it reads ``vector.sim_params`` and
the signature to fill a simulation request. The LLM Architect (Phase 11) returns
the *same* :class:`SimSpec` type after reasoning about what "realistic" means.
"""

from __future__ import annotations

import re
from datetime import datetime

from chakravyuh.schema.artifacts import DistSpec, SimSpec
from chakravyuh.schema.enums import AttackClass
from chakravyuh.schema.genome import AttackVector

__all__ = ["attack_class_of", "spec_from_vector"]

_DEFAULT_BASE_RATE = 0.03
_DEFAULT_AMOUNT = (100.0, 25000.0)
_CLASS_RE = re.compile(r"([IGX][1-9])")


def attack_class_of(vector: AttackVector) -> AttackClass:
    """Map a vector to its PRD taxonomy class (``I3-FANOUT`` / ``A2.I3b`` -> ``I3``)."""

    for candidate in (vector.taxonomy_ref.rsplit(".", 1)[-1], vector.vector_id):
        match = _CLASS_RE.search(candidate)
        if match:
            return AttackClass(match.group(1))
    return AttackClass.UNKNOWN


def _amount_dist(vector: AttackVector) -> DistSpec:
    rng = vector.sim_params.get("amount_range")
    if isinstance(rng, (list, tuple)) and len(rng) == 2:  # noqa: PLR2004 - a (low, high) pair
        low, high = float(rng[0]), float(rng[1])
    else:
        low, high = _DEFAULT_AMOUNT
    return DistSpec(family="lognormal", params={"low": low, "high": high})


def _persona(vector: AttackVector) -> dict[str, object]:
    raw = vector.sim_params.get("persona")
    if isinstance(raw, dict):
        return dict(raw)
    if raw is not None:
        return {"tag": str(raw)}
    return {}


def _velocity_profile(vector: AttackVector) -> dict[str, float]:
    out: dict[str, float] = {}
    for shift in vector.signature.values():
        if shift.field.startswith("txn_velocity") and isinstance(shift.magnitude, (int, float)):
            out[shift.field] = float(shift.magnitude)
    return out


def spec_from_vector(
    vector: AttackVector,
    *,
    n_records: int,
    seed: int,
    as_of: datetime | None = None,
) -> SimSpec:
    """Build the simulation request for ``vector`` at the requested size and seed."""

    params = vector.sim_params
    hop_count = params.get("hop_count")
    return SimSpec(
        vector_id=vector.vector_id,
        n_records=n_records,
        base_rate=float(params.get("base_rate", _DEFAULT_BASE_RATE)),
        rail=vector.rail,
        channel_mix={vector.channel.value: 1.0},
        amount_dist=_amount_dist(vector),
        velocity_profile=_velocity_profile(vector),
        hop_count=int(hop_count) if isinstance(hop_count, (int, float)) else None,
        persona=_persona(vector),
        edge_cases=[str(e) for e in params.get("edge_cases", [])],
        rng_seed=seed,
        as_of=as_of,
    )

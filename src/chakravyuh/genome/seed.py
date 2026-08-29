"""Load ``configs/seeds/genome_seed.yaml`` into validated :class:`AttackVector` rows.

Validation is pydantic's: enum membership, and — for ``target: RAIL`` vectors —
the Grounder rule that every ``signature[*].field`` names a real schema column.
A malformed vector raises :class:`ValueError` naming the offending ``vector_id``.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.genome import AttackVector

__all__ = ["DEFAULT_SEED_PATH", "load_seed", "seed_store"]

DEFAULT_SEED_PATH = PROJECT_ROOT / "configs" / "seeds" / "genome_seed.yaml"


def load_seed(path: Path | None = None) -> list[AttackVector]:
    """Parse and validate every vector in the seed YAML."""

    path = path or DEFAULT_SEED_PATH
    raw = yaml.safe_load(path.read_text()) or {}
    entries = raw.get("vectors", [])

    vectors: list[AttackVector] = []
    for entry in entries:
        vid = entry.get("vector_id", "<no vector_id>") if isinstance(entry, dict) else "<malformed>"
        try:
            vectors.append(AttackVector.model_validate(entry))
        except ValidationError as exc:
            raise ValueError(f"invalid genome seed vector {vid!r}: {exc}") from exc
    return vectors


def seed_store(store: GenomeStore, path: Path | None = None, *, replace: bool = False) -> int:
    """Load the seed and insert every vector into ``store``. Returns the count."""

    if store.count() > 0:
        if not replace:
            raise RuntimeError("genome store is already seeded; pass replace=True to reseed it")
        store.clear()

    vectors = load_seed(path)
    for vector in vectors:
        store.add_vector(vector)
    return len(vectors)

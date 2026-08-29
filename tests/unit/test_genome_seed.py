"""Tests for loading and validating the Attack Genome seed."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from chakravyuh.genome.seed import load_seed, seed_store
from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.enums import GenomeTarget
from chakravyuh.schema.records import CANONICAL_COLUMNS

_MIN_VECTORS = 30
_GOOD_VECTOR = {
    "vector_id": "T1",
    "name": "toy vector",
    "taxonomy_ref": "A2.I1",
    "rail": "UPI",
    "channel": "COLLECT",
    "signature": {
        "amount": {"field": "amount", "direction": "increase", "magnitude": 3.0, "note": "big"},
    },
    "sim_params": {"base_rate": 0.03},
}


class TestDefaultSeed:
    def test_loads_at_least_thirty_validated_vectors(self) -> None:
        vectors = load_seed()
        assert len(vectors) >= _MIN_VECTORS

    def test_covers_every_taxonomy_family(self) -> None:
        prefixes = {v.taxonomy_ref.split(".")[-1][0] for v in load_seed()}
        assert {"I", "G", "X"} <= prefixes

    def test_has_all_nine_india_and_eight_card_classes(self) -> None:
        refs = {v.taxonomy_ref.rsplit(".", 1)[-1] for v in load_seed()}
        assert {f"I{i}" for i in range(1, 10)} <= refs
        assert {f"G{i}" for i in range(1, 9)} <= refs

    def test_every_rail_vector_signature_names_a_canonical_column(self) -> None:
        for v in load_seed():
            if v.target is GenomeTarget.RAIL:
                for shift in v.signature.values():
                    assert shift.field in CANONICAL_COLUMNS

    def test_vector_ids_are_unique(self) -> None:
        ids = [v.vector_id for v in load_seed()]
        assert len(ids) == len(set(ids))

    def test_includes_mesh_vectors_for_the_agentic_amplifiers(self) -> None:
        mesh = [v for v in load_seed() if v.target is GenomeTarget.MESH]
        assert mesh, "expected at least one MESH vector (X4/X5 attacks on the agent layer)"


class TestSeedValidation:
    def test_rejects_a_signature_field_not_in_the_schema(self, tmp_path: Path) -> None:
        bad = dict(_GOOD_VECTOR)
        bad["signature"] = {
            "ghost": {"field": "moon_phase", "direction": "increase", "magnitude": 1.0, "note": "x"}
        }
        path = tmp_path / "bad_seed.yaml"
        path.write_text(yaml.safe_dump({"vectors": [bad]}))
        with pytest.raises(ValueError, match=r"moon_phase|canonical"):
            load_seed(path)

    def test_reports_the_offending_vector_id(self, tmp_path: Path) -> None:
        bad = dict(_GOOD_VECTOR)
        bad["vector_id"] = "BROKEN"
        bad["rail"] = "NOT_A_RAIL"
        path = tmp_path / "bad_seed.yaml"
        path.write_text(yaml.safe_dump({"vectors": [bad]}))
        with pytest.raises(ValueError, match="BROKEN"):
            load_seed(path)


class TestSeedStore:
    def test_populates_the_store_and_returns_the_count(self, tmp_path: Path) -> None:
        store = GenomeStore(tmp_path / "g.duckdb")
        n = seed_store(store)
        assert n >= _MIN_VECTORS
        assert store.count() == n

    def test_refuses_to_seed_a_non_empty_store_without_replace(self, tmp_path: Path) -> None:
        store = GenomeStore(tmp_path / "g.duckdb")
        seed_store(store)
        with pytest.raises(RuntimeError, match="already"):
            seed_store(store)

    def test_replace_reseeds_a_populated_store(self, tmp_path: Path) -> None:
        store = GenomeStore(tmp_path / "g.duckdb")
        seed_store(store)
        n = seed_store(store, replace=True)
        assert store.count() == n

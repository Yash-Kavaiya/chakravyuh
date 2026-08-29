"""Tests for the DuckDB-backed Attack Genome registry."""

from __future__ import annotations

from pathlib import Path

import pytest

from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.enums import Channel, GenomeStatus, GenomeTarget, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift


def _vector(vector_id: str = "I1", **overrides: object) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": vector_id,
        "name": f"vector {vector_id}",
        "taxonomy_ref": f"A2.{vector_id}",
        "rail": Rail.UPI,
        "channel": Channel.COLLECT,
        "signature": {
            "is_new_payee": SignatureShift(
                field="is_new_payee", direction="categorical", magnitude="true", note="fresh payee"
            ),
        },
        "sim_params": {"base_rate": 0.04},
        "rank": 0.5,
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


@pytest.fixture
def store(tmp_path: Path) -> GenomeStore:
    return GenomeStore(tmp_path / "genome.duckdb")


class TestCrud:
    def test_add_then_get_round_trips_the_vector(self, store: GenomeStore) -> None:
        v = _vector("I3", rail=Rail.IMPS)
        store.add_vector(v)
        assert store.get("I3") == v

    def test_get_missing_vector_raises_key_error(self, store: GenomeStore) -> None:
        with pytest.raises(KeyError):
            store.get("nope")

    def test_add_duplicate_vector_id_raises(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        with pytest.raises(ValueError, match="I1"):
            store.add_vector(_vector("I1"))

    def test_count_reflects_added_vectors(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.add_vector(_vector("I2"))
        assert store.count() == 2

    def test_clear_removes_every_vector_and_its_recall_history(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.record_recall("I1", round_id=1, recall_at_fpr=0.4, fpr=0.01)
        store.clear()
        assert store.count() == 0
        store.add_vector(_vector("I1"))
        assert store.recall_history("I1") == []


class TestSetRank:
    def test_set_rank_persists_and_reorders_the_listing(self, store: GenomeStore) -> None:
        store.add_vector(_vector("a", rank=0.0))
        store.add_vector(_vector("b", rank=0.0))
        store.set_rank("a", 0.9)
        store.set_rank("b", 0.2)
        assert [v.vector_id for v in store.list_vectors(order_by="rank")] == ["a", "b"]
        assert store.get("a").rank == 0.9

    def test_set_rank_bumps_the_version(self, store: GenomeStore) -> None:
        store.add_vector(_vector("a"))
        before = store.version
        store.set_rank("a", 0.5)
        assert store.version == before + 1


class TestList:
    def test_filters_by_rail(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1", rail=Rail.UPI))
        store.add_vector(_vector("G1", rail=Rail.CARD, channel=Channel.CNP))
        ids = [v.vector_id for v in store.list_vectors(rail=Rail.CARD)]
        assert ids == ["G1"]

    def test_filters_by_status(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.add_vector(_vector("I2"))
        store.update_status("I2", GenomeStatus.SIMULATED, round_id=1)
        ids = [v.vector_id for v in store.list_vectors(status=GenomeStatus.SIMULATED)]
        assert ids == ["I2"]

    def test_orders_by_rank_descending(self, store: GenomeStore) -> None:
        store.add_vector(_vector("low", rank=0.1))
        store.add_vector(_vector("high", rank=0.9))
        store.add_vector(_vector("mid", rank=0.5))
        assert [v.vector_id for v in store.list_vectors(order_by="rank")] == ["high", "mid", "low"]

    def test_filters_by_target(self, store: GenomeStore) -> None:
        store.add_vector(_vector("rail1"))
        store.add_vector(
            _vector("mesh1", target=GenomeTarget.MESH, signature={}, channel=Channel.INTENT)
        )
        assert [v.vector_id for v in store.list_vectors(target=GenomeTarget.MESH)] == ["mesh1"]


class TestVersioning:
    def test_starts_at_version_one(self, store: GenomeStore) -> None:
        assert store.version == 1

    def test_each_mutation_bumps_the_version(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        assert store.version == 2
        store.update_status("I1", GenomeStatus.SIMULATED, round_id=1)
        assert store.version == 3
        store.record_recall("I1", round_id=1, recall_at_fpr=0.4, fpr=0.01)
        assert store.version == 4

    def test_version_survives_reopening_the_store(self, tmp_path: Path) -> None:
        path = tmp_path / "g.duckdb"
        first = GenomeStore(path)
        first.add_vector(_vector("I1"))
        first.close()

        reopened = GenomeStore(path)
        assert reopened.version == 2
        assert reopened.get("I1").vector_id == "I1"


class TestStatusTransitions:
    def test_legal_transition_is_applied_and_persisted(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.update_status("I1", GenomeStatus.SIMULATED, round_id=2)
        got = store.get("I1")
        assert got.status is GenomeStatus.SIMULATED
        assert got.updated_round == 2

    def test_illegal_transition_raises_and_leaves_state_unchanged(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))  # SEEDED
        with pytest.raises(ValueError, match="transition"):
            store.update_status("I1", GenomeStatus.DEFENDED, round_id=1)
        assert store.get("I1").status is GenomeStatus.SEEDED


class TestRecall:
    def test_recall_history_is_returned_in_round_order(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.record_recall("I1", round_id=2, recall_at_fpr=0.55, fpr=0.011)
        store.record_recall("I1", round_id=1, recall_at_fpr=0.30, fpr=0.009)
        history = store.recall_history("I1")
        assert [p.round_id for p in history] == [1, 2]
        assert history[1].recall_at_fpr == 0.55

    def test_record_recall_updates_current_recall_on_the_vector(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        store.record_recall("I1", round_id=1, recall_at_fpr=0.30, fpr=0.01)
        store.record_recall("I1", round_id=2, recall_at_fpr=0.62, fpr=0.01)
        assert store.get("I1").current_recall == 0.62


class TestSnapshot:
    def test_snapshot_round_trips_every_vector(self, store: GenomeStore, tmp_path: Path) -> None:
        store.add_vector(_vector("I1"))
        store.add_vector(_vector("G1", rail=Rail.CARD, channel=Channel.CNP))

        path = store.snapshot(round_id=3)
        assert path.exists()

        restored = GenomeStore.load_snapshot(path)
        assert {v.vector_id for v in restored} == {"I1", "G1"}
        assert store.get("I1") in restored

    def test_snapshot_records_the_round_and_version(self, store: GenomeStore) -> None:
        store.add_vector(_vector("I1"))
        path = store.snapshot(round_id=5)
        meta = GenomeStore.read_snapshot_meta(path)
        assert meta["round_id"] == 5
        assert meta["version"] == store.version

    def test_mesh_vector_with_empty_signature_round_trips(self, store: GenomeStore) -> None:
        mesh = AttackVector.model_validate(
            {
                "vector_id": "X5-MESH-01",
                "name": "Prompt injection into Scout",
                "taxonomy_ref": "A4.X5",
                "rail": Rail.UPI,
                "channel": Channel.INTENT,
                "target": GenomeTarget.MESH,
                "signature": {},
            }
        )
        store.add_vector(mesh)
        assert store.get("X5-MESH-01") == mesh

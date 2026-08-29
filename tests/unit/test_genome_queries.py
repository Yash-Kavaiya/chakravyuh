"""Tests for the Attack Genome derived views: ranked backlog, recall, transitions."""

from __future__ import annotations

from pathlib import Path

import pytest

from chakravyuh.genome import queries
from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.enums import Channel, GenomeStatus, GenomeTarget, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift


def _vector(vector_id: str, **overrides: object) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": vector_id,
        "name": vector_id,
        "taxonomy_ref": f"A2.{vector_id}",
        "rail": Rail.UPI,
        "channel": Channel.INTENT,
        "signature": {
            "amount": SignatureShift(field="amount", direction="increase", magnitude=2.0, note="x"),
        },
        "novelty": 0.5,
        "plausibility": 0.5,
        "impact": 0.5,
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


@pytest.fixture
def store(tmp_path: Path) -> GenomeStore:
    return GenomeStore(tmp_path / "g.duckdb")


class TestPriority:
    def test_high_impact_unseen_vector_outranks_low_impact_one(self) -> None:
        hot = _vector("hot", impact=0.9, plausibility=0.9)
        cold = _vector("cold", impact=0.1, plausibility=0.1)
        assert queries.priority(hot) > queries.priority(cold)

    def test_low_current_recall_raises_priority(self) -> None:
        base = _vector("v", impact=0.5)
        weak = base.model_copy(update={"current_recall": 0.05})
        strong = base.model_copy(update={"current_recall": 0.95})
        assert queries.priority(weak) > queries.priority(strong)

    def test_evading_status_raises_priority_over_defended(self) -> None:
        defended = _vector("d", status=GenomeStatus.DEFENDED, current_recall=0.6)
        evading = _vector("e", status=GenomeStatus.EVADING, current_recall=0.6)
        assert queries.priority(evading) > queries.priority(defended)


class TestRankedBacklog:
    def test_excludes_mesh_vectors_by_default(self, store: GenomeStore) -> None:
        store.add_vector(_vector("rail1"))
        store.add_vector(_vector("mesh1", target=GenomeTarget.MESH, signature={}))
        ids = [v.vector_id for v in queries.ranked_backlog(store)]
        assert ids == ["rail1"]

    def test_sorted_by_priority_descending(self, store: GenomeStore) -> None:
        store.add_vector(_vector("lo", impact=0.1, plausibility=0.1, novelty=0.1))
        store.add_vector(_vector("hi", impact=0.9, plausibility=0.9, novelty=0.9))
        store.add_vector(_vector("mid", impact=0.5, plausibility=0.5, novelty=0.5))
        assert [v.vector_id for v in queries.ranked_backlog(store)] == ["hi", "mid", "lo"]

    def test_respects_the_limit(self, store: GenomeStore) -> None:
        for i in range(5):
            store.add_vector(_vector(f"v{i}", impact=i / 10))
        assert len(queries.ranked_backlog(store, limit=2)) == 2


class TestRefreshRanks:
    def test_persists_priority_into_the_rank_column(self, store: GenomeStore) -> None:
        store.add_vector(_vector("lo", impact=0.1, plausibility=0.1, novelty=0.1))
        store.add_vector(_vector("hi", impact=0.9, plausibility=0.9, novelty=0.9))
        queries.refresh_ranks(store)
        assert [v.vector_id for v in store.list_vectors(order_by="rank")] == ["hi", "lo"]
        assert store.get("hi").rank == pytest.approx(queries.priority(store.get("hi")))


class TestRecall:
    def test_recall_delta_is_last_minus_first(self, store: GenomeStore) -> None:
        store.add_vector(_vector("v"))
        store.record_recall("v", round_id=1, recall_at_fpr=0.20, fpr=0.01)
        store.record_recall("v", round_id=3, recall_at_fpr=0.65, fpr=0.01)
        assert queries.recall_delta(store, "v") == pytest.approx(0.45)

    def test_recall_delta_is_none_with_fewer_than_two_points(self, store: GenomeStore) -> None:
        store.add_vector(_vector("v"))
        store.record_recall("v", round_id=1, recall_at_fpr=0.2, fpr=0.01)
        assert queries.recall_delta(store, "v") is None


class TestFocus:
    def test_focus_vectors_are_the_k_highest_priority_rail_ids(self, store: GenomeStore) -> None:
        store.add_vector(_vector("a", impact=0.9, plausibility=0.9, novelty=0.9))
        store.add_vector(_vector("b", impact=0.6, plausibility=0.6, novelty=0.6))
        store.add_vector(_vector("c", impact=0.2, plausibility=0.2, novelty=0.2))
        store.add_vector(_vector("m", target=GenomeTarget.MESH, signature={}))
        assert queries.focus_vectors(store, k=2) == ["a", "b"]


class TestTransitions:
    def test_next_status_walks_the_lifecycle(self) -> None:
        assert queries.next_status(GenomeStatus.SEEDED) is GenomeStatus.SIMULATED
        assert queries.next_status(GenomeStatus.SIMULATED) is GenomeStatus.DEFENDED
        assert queries.next_status(GenomeStatus.DEFENDED) is GenomeStatus.EVADING
        assert queries.next_status(GenomeStatus.EVADING) is GenomeStatus.DEFENDED

    def test_advance_moves_the_vector_to_its_next_status(self, store: GenomeStore) -> None:
        store.add_vector(_vector("v"))
        queries.advance(store, "v", round_id=4)
        got = store.get("v")
        assert got.status is GenomeStatus.SIMULATED
        assert got.updated_round == 4

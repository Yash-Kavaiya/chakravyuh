"""Tests for the Attack Genome models — the shared state the whole loop mutates."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from chakravyuh.schema.enums import Amplifier, Channel, GenomeStatus, GenomeTarget, Rail
from chakravyuh.schema.genome import AttackVector, RecallPoint, SignatureShift


def _rail_vector(**overrides: object) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": "I1",
        "name": "UPI collect-request social engineering",
        "taxonomy_ref": "A2.I1",
        "rail": Rail.UPI,
        "channel": Channel.COLLECT,
        "amplifier": Amplifier.X3,
        "signature": {
            "is_new_payee": SignatureShift(
                field="is_new_payee", direction="categorical", magnitude="true", note="fresh payee"
            ),
            "txn_velocity_1h": SignatureShift(
                field="txn_velocity_1h", direction="increase", magnitude=3.0, note="burst"
            ),
        },
        "sim_params": {"base_rate": 0.04, "hop_count": 1},
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


class TestSignatureShift:
    def test_accepts_a_real_schema_field(self) -> None:
        shift = SignatureShift(
            field="beneficiary_fanin_24h", direction="increase", magnitude=10.0, note="fan-in"
        )
        assert shift.field == "beneficiary_fanin_24h"

    def test_rejects_a_field_not_in_the_canonical_schema(self) -> None:
        with pytest.raises(ValidationError, match="canonical"):
            SignatureShift(field="moon_phase", direction="increase", magnitude=1.0, note="nonsense")

    def test_rejects_unknown_direction(self) -> None:
        with pytest.raises(ValidationError):
            SignatureShift(field="amount", direction="sideways", magnitude=1.0, note="x")


class TestAttackVector:
    def test_rail_vector_defaults(self) -> None:
        v = _rail_vector()
        assert v.status is GenomeStatus.SEEDED
        assert v.target is GenomeTarget.RAIL
        assert v.speculative is False
        assert v.version == 1
        assert v.current_recall is None

    def test_grounder_rule_rejects_rail_vector_with_non_schema_signature_field(self) -> None:
        bad = {
            "vector_id": "I1",
            "name": "bad",
            "taxonomy_ref": "A2.I1",
            "rail": Rail.UPI,
            "channel": Channel.COLLECT,
            "signature": {
                "ghost": SignatureShift.model_construct(
                    field="ghost_field", direction="increase", magnitude=1.0, note="x"
                )
            },
        }
        with pytest.raises(ValidationError):
            AttackVector.model_validate(bad)

    def test_mesh_vector_may_have_an_empty_signature(self) -> None:
        v = AttackVector.model_validate(
            {
                "vector_id": "X5-MESH-01",
                "name": "Prompt injection into Scout intel ingest",
                "taxonomy_ref": "A4.X5",
                "rail": Rail.UPI,
                "channel": Channel.INTENT,
                "target": GenomeTarget.MESH,
                "signature": {},
            }
        )
        assert v.target is GenomeTarget.MESH
        assert v.signature == {}

    def test_recall_must_be_a_probability(self) -> None:
        with pytest.raises(ValidationError):
            _rail_vector(current_recall=1.4)

    def test_round_trips_through_json(self) -> None:
        v = _rail_vector()
        assert AttackVector.model_validate_json(v.model_dump_json()) == v


class TestRecallPoint:
    def test_holds_a_round_indexed_measurement(self) -> None:
        pt = RecallPoint(round_id=3, recall_at_fpr=0.71, fpr=0.01)
        assert pt.round_id == 3

    def test_rejects_out_of_range_recall(self) -> None:
        with pytest.raises(ValidationError):
            RecallPoint(round_id=1, recall_at_fpr=1.2, fpr=0.01)

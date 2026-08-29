"""Tests for deriving a SimSpec from an Attack Genome vector (the Architect stub)."""

from __future__ import annotations

import pytest

from chakravyuh.generate.spec import attack_class_of, spec_from_vector
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.enums import AttackClass, Channel, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift


def _vector(vector_id: str = "I1", **overrides: object) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": vector_id,
        "name": vector_id,
        "taxonomy_ref": f"A2.{vector_id}",
        "rail": Rail.UPI,
        "channel": Channel.COLLECT,
        "signature": {
            "txn_velocity_1h": SignatureShift(
                field="txn_velocity_1h", direction="increase", magnitude=3.0, note="burst"
            ),
        },
        "sim_params": {"base_rate": 0.06, "amount_range": [1000, 40000], "hop_count": 4},
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


class TestSpecFromVector:
    def test_carries_the_vector_id_and_the_requested_size_and_seed(self) -> None:
        spec = spec_from_vector(_vector("I3"), n_records=5000, seed=7)
        assert isinstance(spec, SimSpec)
        assert spec.vector_id == "I3"
        assert spec.n_records == 5000
        assert spec.rng_seed == 7

    def test_reads_base_rate_and_hop_count_from_sim_params(self) -> None:
        spec = spec_from_vector(_vector(), n_records=100, seed=1)
        assert spec.base_rate == pytest.approx(0.06)
        assert spec.hop_count == 4

    def test_defaults_base_rate_when_sim_params_is_silent(self) -> None:
        spec = spec_from_vector(_vector(sim_params={}), n_records=100, seed=1)
        assert 0.0 < spec.base_rate <= 0.1
        assert spec.hop_count is None

    def test_amount_range_becomes_a_dist_spec(self) -> None:
        spec = spec_from_vector(_vector(), n_records=100, seed=1)
        assert spec.amount_dist.family
        assert spec.amount_dist.params["low"] == pytest.approx(1000.0)
        assert spec.amount_dist.params["high"] == pytest.approx(40000.0)

    def test_channel_mix_defaults_to_the_vector_channel(self) -> None:
        spec = spec_from_vector(_vector(channel=Channel.QR), n_records=100, seed=1)
        assert spec.channel_mix == {"QR": 1.0}

    def test_carries_the_vector_rail(self) -> None:
        spec = spec_from_vector(_vector(rail=Rail.IMPS), n_records=100, seed=1)
        assert spec.rail is Rail.IMPS

    def test_velocity_profile_picks_up_numeric_velocity_shifts(self) -> None:
        spec = spec_from_vector(_vector(), n_records=100, seed=1)
        assert spec.velocity_profile["txn_velocity_1h"] == pytest.approx(3.0)

    def test_string_persona_is_wrapped_into_a_dict(self) -> None:
        spec = spec_from_vector(
            _vector(sim_params={"base_rate": 0.02, "persona": "elderly"}), n_records=10, seed=1
        )
        assert spec.persona == {"tag": "elderly"}

    def test_is_deterministic(self) -> None:
        a = spec_from_vector(_vector("G1"), n_records=200, seed=3)
        b = spec_from_vector(_vector("G1"), n_records=200, seed=3)
        assert a == b


class TestAttackClassOf:
    @pytest.mark.parametrize(
        ("vid", "ref", "expected"),
        [
            ("I1", "A2.I1", AttackClass.I1),
            ("I3-FANOUT", "A2.I3b", AttackClass.I3),
            ("G1-DISTRIBUTED", "A3.G1b", AttackClass.G1),
            ("X4-MESH", "A4.X4", AttackClass.X4),
        ],
    )
    def test_maps_vector_to_its_taxonomy_class(
        self, vid: str, ref: str, expected: AttackClass
    ) -> None:
        v = _vector(vid, taxonomy_ref=ref)
        assert attack_class_of(v) is expected

    def test_unrecognised_taxonomy_is_unknown(self) -> None:
        assert attack_class_of(_vector("mystery", taxonomy_ref="A9.ZZ")) is AttackClass.UNKNOWN


def test_amount_dist_falls_back_to_a_default_range() -> None:
    spec = spec_from_vector(_vector(sim_params={"base_rate": 0.02}), n_records=50, seed=1)
    assert spec.amount_dist.params["high"] > spec.amount_dist.params["low"] > 0

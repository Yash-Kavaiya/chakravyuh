"""Tests for the typology injectors — legit rows -> labelled fraud with a signature."""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.generate.rail_sim import RailSimulator
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.generate.typologies import CardTestingInjector, MuleInjector, injector_for
from chakravyuh.generate.typologies.base import GenericSignatureInjector
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.enums import Channel, Label, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.schema.records import validate_records


def _vector(
    vector_id: str, signature: dict[str, SignatureShift], **overrides: object
) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": vector_id,
        "name": vector_id,
        "taxonomy_ref": f"A2.{vector_id}",
        "rail": Rail.UPI,
        "channel": Channel.INTENT,
        "signature": signature,
        "sim_params": {"base_rate": 0.1},
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


def _legit(spec: SimSpec) -> pd.DataFrame:
    return RailSimulator().simulate(spec)


class TestGenericInjector:
    def test_fraud_rows_are_labelled_with_the_taxonomy_class(self) -> None:
        v = _vector(
            "I1",
            {
                "is_new_payee": SignatureShift(
                    field="is_new_payee", direction="categorical", magnitude="true", note="x"
                )
            },
        )
        spec = spec_from_vector(v, n_records=300, seed=1)
        fraud = GenericSignatureInjector().inject(
            _legit(spec), spec, v, n=40, rng=np.random.default_rng(1)
        )
        assert len(fraud) == 40
        assert (fraud["label"] == Label.FRAUD).all()
        assert (fraud["attack_class"] == "I1").all()

    def test_increase_shift_raises_the_field_above_the_legit_mean(self) -> None:
        v = _vector(
            "I6",
            {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=4.0, note="x"
                )
            },
        )
        spec = spec_from_vector(v, n_records=400, seed=2)
        legit = _legit(spec)
        fraud = GenericSignatureInjector().inject(
            legit, spec, v, n=80, rng=np.random.default_rng(2)
        )
        assert fraud["amount"].mean() > 2 * legit["amount"].mean()

    def test_decrease_shift_lowers_the_field_and_stays_in_range(self) -> None:
        v = _vector(
            "I7",
            {
                "session_behavior_score": SignatureShift(
                    field="session_behavior_score", direction="decrease", magnitude=0.3, note="x"
                )
            },
        )
        spec = spec_from_vector(v, n_records=300, seed=3)
        legit = _legit(spec)
        fraud = GenericSignatureInjector().inject(
            legit, spec, v, n=60, rng=np.random.default_rng(3)
        )
        assert fraud["session_behavior_score"].mean() < legit["session_behavior_score"].mean()
        assert fraud["session_behavior_score"].between(0.0, 1.0).all()

    def test_categorical_true_shift_sets_the_boolean(self) -> None:
        v = _vector(
            "I1",
            {
                "is_new_payee": SignatureShift(
                    field="is_new_payee", direction="categorical", magnitude="true", note="x"
                )
            },
        )
        spec = spec_from_vector(v, n_records=200, seed=4)
        fraud = GenericSignatureInjector().inject(
            _legit(spec), spec, v, n=50, rng=np.random.default_rng(4)
        )
        assert fraud["is_new_payee"].all()

    def test_is_deterministic(self) -> None:
        v = _vector(
            "I9",
            {
                "txn_velocity_24h": SignatureShift(
                    field="txn_velocity_24h", direction="increase", magnitude=5.0, note="x"
                )
            },
        )
        spec = spec_from_vector(v, n_records=250, seed=5)
        legit = _legit(spec)
        a = GenericSignatureInjector().inject(legit, spec, v, n=50, rng=np.random.default_rng(9))
        b = GenericSignatureInjector().inject(legit, spec, v, n=50, rng=np.random.default_rng(9))
        pd.testing.assert_frame_equal(a, b)

    def test_output_concatenated_with_legit_passes_schema_validation(self) -> None:
        v = _vector(
            "I2",
            {
                "mandate_id": SignatureShift(
                    field="mandate_id", direction="structural", magnitude="new-high-cap", note="x"
                ),
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=2.5, note="x"
                ),
            },
            channel=Channel.MANDATE,
        )
        spec = spec_from_vector(v, n_records=300, seed=6)
        legit = _legit(spec)
        fraud = GenericSignatureInjector().inject(
            legit, spec, v, n=40, rng=np.random.default_rng(6)
        )
        validate_records(pd.concat([legit, fraud], ignore_index=True))


class TestRegistry:
    def test_mule_classes_get_the_mule_injector(self) -> None:
        sig = {
            "beneficiary_fanin_24h": SignatureShift(
                field="beneficiary_fanin_24h", direction="increase", magnitude=8.0, note="x"
            )
        }
        assert isinstance(injector_for(_vector("I3", sig)), MuleInjector)
        assert isinstance(
            injector_for(_vector("I3-FANOUT", sig, taxonomy_ref="A2.I3b")), MuleInjector
        )

    def test_card_testing_class_gets_the_card_testing_injector(self) -> None:
        sig = {
            "amount": SignatureShift(field="amount", direction="decrease", magnitude=0.05, note="x")
        }
        v = _vector("G1", sig, rail=Rail.CARD, channel=Channel.CNP, taxonomy_ref="A3.G1")
        assert isinstance(injector_for(v), CardTestingInjector)

    def test_other_classes_fall_back_to_generic(self) -> None:
        sig = {
            "amount": SignatureShift(field="amount", direction="increase", magnitude=2.0, note="x")
        }
        assert isinstance(injector_for(_vector("I6", sig)), GenericSignatureInjector)


class TestMuleInjector:
    def test_builds_a_measurable_fan_in_and_hop_structure(self) -> None:
        v = _vector(
            "I3",
            {
                "beneficiary_fanin_24h": SignatureShift(
                    field="beneficiary_fanin_24h", direction="increase", magnitude=8.0, note="x"
                ),
                "payer_dormancy_days": SignatureShift(
                    field="payer_dormancy_days", direction="increase", magnitude=30.0, note="x"
                ),
            },
            rail=Rail.IMPS,
            sim_params={"base_rate": 0.1, "hop_count": 5},
        )
        spec = spec_from_vector(v, n_records=400, seed=7)
        legit = _legit(spec)
        fraud = MuleInjector().inject(legit, spec, v, n=90, rng=np.random.default_rng(7))
        assert len(fraud) == 90
        assert fraud["beneficiary_fanin_24h"].mean() > legit["beneficiary_fanin_24h"].mean() + 2
        assert fraud["hop_index"].max() >= 1
        assert fraud["payee_vpa_hash"].nunique() < len(fraud)  # shared collectors
        validate_records(pd.concat([legit, fraud], ignore_index=True))


class TestCardTestingInjector:
    def test_produces_low_value_high_velocity_bursts(self) -> None:
        v = _vector(
            "G1",
            {
                "amount": SignatureShift(
                    field="amount", direction="decrease", magnitude=0.05, note="x"
                ),
                "txn_velocity_1h": SignatureShift(
                    field="txn_velocity_1h", direction="increase", magnitude=20.0, note="x"
                ),
            },
            rail=Rail.CARD,
            channel=Channel.CNP,
            taxonomy_ref="A3.G1",
        )
        spec = spec_from_vector(v, n_records=400, seed=8)
        legit = _legit(spec)
        fraud = CardTestingInjector().inject(legit, spec, v, n=100, rng=np.random.default_rng(8))
        assert fraud["amount"].median() < legit["amount"].median()
        assert fraud["txn_velocity_1h"].mean() > legit["txn_velocity_1h"].mean() + 5
        assert fraud["payer_device_id"].nunique() <= 10
        validate_records(pd.concat([legit, fraud], ignore_index=True))

"""Tests for assembling a labelled synthetic batch from a vector + SimSpec."""

from __future__ import annotations

import pandas as pd
import pytest

from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.rail_sim import RailSimulator
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.enums import Channel, Label, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.schema.records import SchemaError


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
        "sim_params": {"base_rate": 0.08},
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


_I6 = _vector(
    "I6",
    {
        "amount": SignatureShift(field="amount", direction="increase", magnitude=4.0, note="x"),
        "is_new_payee": SignatureShift(
            field="is_new_payee", direction="categorical", magnitude="true", note="x"
        ),
    },
)


class TestAssembleBatch:
    def test_fraud_rate_tracks_the_base_rate(self) -> None:
        spec = spec_from_vector(_I6, n_records=1000, seed=1)
        batch = assemble_batch(_I6, spec)
        assert batch.fraud_rate == pytest.approx(spec.base_rate, abs=0.01)
        assert batch.n_fraud == (batch.records["label"] == Label.FRAUD).sum()

    def test_records_are_schema_valid_and_sized(self) -> None:
        spec = spec_from_vector(_I6, n_records=500, seed=2)
        batch = assemble_batch(_I6, spec)
        assert len(batch.records) == 500
        assert batch.records["txn_id"].is_unique

    def test_the_injected_signature_is_measurably_present(self) -> None:
        spec = spec_from_vector(_I6, n_records=1000, seed=3)
        recs = assemble_batch(_I6, spec).records
        fraud = recs[recs["label"] == Label.FRAUD]
        legit = recs[recs["label"] == Label.LEGIT]
        assert fraud["amount"].mean() > 2 * legit["amount"].mean()
        assert fraud["is_new_payee"].mean() > legit["is_new_payee"].mean()

    def test_is_deterministic_for_a_seed(self) -> None:
        spec = spec_from_vector(_I6, n_records=400, seed=7)
        a = assemble_batch(_I6, spec).records
        b = assemble_batch(_I6, spec).records
        pd.testing.assert_frame_equal(a, b)

    def test_records_the_generator_name(self) -> None:
        spec = spec_from_vector(_I6, n_records=200, seed=1)
        assert assemble_batch(_I6, spec, generator="rail_sim").generator == "rail_sim"

    def test_uses_a_supplied_baseline_when_given(self) -> None:
        spec = spec_from_vector(_I6, n_records=300, seed=4)
        baseline = RailSimulator().simulate(spec.model_copy(update={"n_records": 400}))
        baseline["payer_bank"] = "SENTINEL"
        batch = assemble_batch(_I6, spec, baseline=baseline, generator="gaussiancopula")
        assert (
            batch.records.loc[batch.records["label"] == Label.LEGIT, "payer_bank"] == "SENTINEL"
        ).all()
        assert batch.generator == "gaussiancopula"

    def test_rejects_a_schema_violating_baseline(self) -> None:
        spec = spec_from_vector(_I6, n_records=200, seed=5)
        bad = RailSimulator().simulate(spec.model_copy(update={"n_records": 250}))
        bad.loc[bad.index[0], "amount"] = -10.0
        with pytest.raises(SchemaError):
            assemble_batch(_I6, spec, baseline=bad)


def test_mule_vector_assembles_a_graph_signature() -> None:
    v = _vector(
        "I3",
        {
            "beneficiary_fanin_24h": SignatureShift(
                field="beneficiary_fanin_24h", direction="increase", magnitude=8.0, note="x"
            )
        },
        rail=Rail.IMPS,
        sim_params={"base_rate": 0.1, "hop_count": 5},
    )
    spec = spec_from_vector(v, n_records=600, seed=6)
    recs = assemble_batch(v, spec).records
    fraud = recs[recs["label"] == Label.FRAUD]
    legit = recs[recs["label"] == Label.LEGIT]
    assert fraud["beneficiary_fanin_24h"].mean() > legit["beneficiary_fanin_24h"].mean() + 3
    assert fraud["hop_index"].max() >= 1

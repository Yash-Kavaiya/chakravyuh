"""End-to-end fidelity gating: a matched batch passes, a corrupted one fails."""

from __future__ import annotations

import pytest

from chakravyuh.detect.train import ModelConfig
from chakravyuh.fidelity.gate import FidelityConfig, FidelityGate
from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.artifacts import FidelityReport
from chakravyuh.schema.enums import Channel, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift

pytestmark = pytest.mark.slow

_FAST = ModelConfig(xgb={"n_estimators": 50, "max_depth": 3, "learning_rate": 0.25})


def _vector() -> AttackVector:
    return AttackVector.model_validate(
        {
            "vector_id": "I1",
            "name": "collect scam",
            "taxonomy_ref": "A2.I1",
            "rail": Rail.UPI,
            "channel": Channel.COLLECT,
            "signature": {
                "is_new_payee": SignatureShift(
                    field="is_new_payee", direction="categorical", magnitude="true", note="x"
                ),
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=2.0, note="x"
                ),
            },
            "sim_params": {"base_rate": 0.08},
        }
    )


def _gate() -> FidelityGate:
    return FidelityGate(FidelityConfig(n_folds=3), utility_cfg=_FAST)


def test_a_distribution_matched_batch_passes() -> None:
    vector = _vector()
    real = assemble_batch(vector, spec_from_vector(vector, n_records=900, seed=1)).records
    synth = assemble_batch(vector, spec_from_vector(vector, n_records=900, seed=2)).records

    report = _gate().evaluate(real, synth, batch_id="b_i1_r000_s2", round_id=0)

    assert isinstance(report, FidelityReport)
    assert report.passed, report.failures
    assert FidelityReport.model_validate_json(report.model_dump_json()) == report


def test_a_column_corrupted_batch_fails_with_named_reasons() -> None:
    vector = _vector()
    real = assemble_batch(vector, spec_from_vector(vector, n_records=900, seed=1)).records
    synth = assemble_batch(vector, spec_from_vector(vector, n_records=900, seed=2)).records
    synth = synth.copy()
    synth["amount"] = synth["amount"] * 50.0
    synth["rail"] = "RTGS"
    synth["channel"] = "POS"

    report = _gate().evaluate(real, synth, batch_id="b_bad", round_id=1)

    assert not report.passed
    joined = " ".join(report.failures)
    assert "discriminator_auc" in joined
    assert "tvd_mean" in joined or "wasserstein_amount" in joined

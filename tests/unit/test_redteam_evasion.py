"""Tests for the evasion engine, driven by a controllable linear detector."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from chakravyuh.redteam.evasion import EvasionContext, EvasionEngine
from chakravyuh.schema.artifacts import EvasionResult
from chakravyuh.schema.enums import AttackClass
from chakravyuh.schema.genome import AttackVector, SignatureShift


class _LinearDetector:
    """A transparent stand-in: risk rises with amount and velocity.

    ``threshold`` is the operating point, so a lower threshold catches more and
    is harder to evade — exactly the knob the plan's weak/strong contrast needs.
    """

    def __init__(self, threshold: float) -> None:
        self.threshold = threshold

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        amount = pd.to_numeric(df["amount"], errors="coerce").fillna(0).to_numpy()
        velocity = pd.to_numeric(df["txn_velocity_24h"], errors="coerce").fillna(0).to_numpy()
        z = amount / 3000.0 + velocity / 6.0 - 2.5
        return 1.0 / (1.0 + np.exp(-z))


def _vector() -> AttackVector:
    return AttackVector.model_validate(
        {
            "vector_id": "I6",
            "name": "big transfer scam",
            "taxonomy_ref": "A2.I6",
            "rail": "UPI",
            "channel": "INTENT",
            "signature": {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=3.0, note="x"
                ),
                "txn_velocity_24h": SignatureShift(
                    field="txn_velocity_24h", direction="increase", magnitude=4.0, note="x"
                ),
            },
            "sim_params": {"base_rate": 0.25, "amount_range": [800, 6000]},
        }
    )


def _ctx(**kw: object) -> EvasionContext:
    return EvasionContext(round_id=1, rng=np.random.default_rng(7), n_per_vector=300, **kw)  # type: ignore[arg-type]


class TestRun:
    def test_result_is_well_formed(self) -> None:
        result = EvasionEngine().run(_LinearDetector(0.5), [_vector()], _ctx())
        assert isinstance(result, EvasionResult)
        assert result.round_id == 1
        assert result.probes > 0
        assert 0.0 <= result.evasion_rate <= 1.0
        assert set(result.by_class) == {AttackClass.I6}

    def test_a_lax_detector_is_evaded_more_than_a_strict_one(self) -> None:
        lax = EvasionEngine().run(_LinearDetector(0.75), [_vector()], _ctx(attempts=8))
        strict = EvasionEngine().run(_LinearDetector(0.25), [_vector()], _ctx(attempts=8))
        assert lax.evasion_rate > 0.0
        assert lax.evasion_rate > strict.evasion_rate + 0.05

    def test_mutation_finds_survivors_the_baseline_caught(self) -> None:
        # strict threshold: the raw fraud is mostly caught, so evasions are new
        result = EvasionEngine().run(_LinearDetector(0.35), [_vector()], _ctx(attempts=12))
        assert result.survivors, "expected at least one surviving variant"
        variant = result.survivors[0]
        assert variant.parent_vector_id == "I6"
        assert variant.mutations
        assert variant.n_samples > 0
        assert 0.0 <= variant.mean_score <= 1.0

    def test_writes_a_curriculum_batch_when_out_root_is_set(self, tmp_path: Path) -> None:
        result = EvasionEngine().run(_LinearDetector(0.6), [_vector()], _ctx(out_root=tmp_path))
        assert result.curriculum_batch_id == "curriculum_r001"
        records = pd.read_parquet(tmp_path / "curriculum_r001" / "records.parquet")
        assert len(records) > 0
        assert "sample_weight" in records.columns

    def test_no_curriculum_without_an_out_root(self) -> None:
        result = EvasionEngine().run(_LinearDetector(0.6), [_vector()], _ctx())
        assert result.curriculum_batch_id is None

    def test_by_class_covers_every_probed_vector(self) -> None:
        g1 = AttackVector.model_validate(
            {
                "vector_id": "G1",
                "name": "card testing",
                "taxonomy_ref": "A3.G1",
                "rail": "CARD",
                "channel": "CNP",
                "signature": {
                    "amount": SignatureShift(
                        field="amount", direction="decrease", magnitude=0.05, note="x"
                    )
                },
                "sim_params": {"base_rate": 0.2},
            }
        )
        result = EvasionEngine().run(_LinearDetector(0.5), [_vector(), g1], _ctx())
        assert set(result.by_class) == {AttackClass.I6, AttackClass.G1}

    def test_is_deterministic_for_a_seed(self) -> None:
        det = _LinearDetector(0.5)
        a = EvasionEngine().run(det, [_vector()], _ctx())
        b = EvasionEngine().run(det, [_vector()], _ctx())
        assert a.model_dump() == b.model_dump()

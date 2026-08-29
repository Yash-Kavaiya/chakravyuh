"""Tests for the privacy probes: distance-to-closest-record and membership inference."""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.fidelity.privacy import privacy_report
from tests.fixtures.factories import make_txn_frame


def _real(n: int, *, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = make_txn_frame(n)
    df["amount"] = rng.gamma(2.0, 250.0, n).round(2) + 1.0
    df["txn_velocity_24h"] = rng.poisson(5.0, n)
    df["session_behavior_score"] = rng.beta(2.0, 8.0, n).round(4)
    df["channel"] = rng.choice(["INTENT", "COLLECT", "QR"], n)
    return df


def test_an_independent_synthetic_sample_is_not_a_privacy_risk() -> None:
    real = _real(500, seed=1)
    synth = _real(500, seed=999)  # same distribution, unrelated draws
    report = privacy_report(real, synth)
    assert report["dcr_p5"] > 0.0
    assert 0.3 < report["mia_auc"] < 0.7


def test_a_batch_that_copies_real_rows_leaks() -> None:
    real = _real(500, seed=2)
    synth = real.sample(n=500, replace=True, random_state=0).reset_index(drop=True)
    report = privacy_report(real, synth)
    assert report["dcr_p5"] < 1e-6
    assert report["mia_auc"] > 0.6


def test_is_deterministic() -> None:
    real = _real(300, seed=3)
    synth = _real(300, seed=4)
    assert privacy_report(real, synth, random_state=11) == privacy_report(
        real, synth, random_state=11
    )

"""Tests for the real-vs-synthetic discriminator AUC."""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.fidelity.discriminator import discriminator_auc
from tests.fixtures.factories import make_txn_frame


def _frame(
    n: int, *, seed: int, amount_lo: float = 50.0, amount_hi: float = 4000.0
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = make_txn_frame(n)
    df["amount"] = rng.uniform(amount_lo, amount_hi, n).round(2)
    df["txn_velocity_24h"] = rng.poisson(6.0, n)
    df["channel"] = rng.choice(["INTENT", "COLLECT", "QR"], n)
    return df


def test_same_distribution_is_near_chance() -> None:
    real = _frame(500, seed=1)
    synth = _frame(500, seed=2)
    assert discriminator_auc(real, synth, n_folds=3) < 0.65


def test_disjoint_distributions_are_almost_perfectly_separable() -> None:
    real = _frame(400, seed=1, amount_lo=1.0, amount_hi=50.0)
    synth = _frame(400, seed=2, amount_lo=20_000.0, amount_hi=60_000.0)
    synth["channel"] = "POS"
    assert discriminator_auc(real, synth, n_folds=3) > 0.9


def test_is_deterministic_for_a_random_state() -> None:
    real = _frame(300, seed=1)
    synth = _frame(300, seed=9, amount_lo=200.0, amount_hi=8000.0)
    a = discriminator_auc(real, synth, n_folds=3, random_state=7)
    b = discriminator_auc(real, synth, n_folds=3, random_state=7)
    assert a == b

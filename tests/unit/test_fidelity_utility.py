"""Tests for TSTR / TRTR downstream utility."""

from __future__ import annotations

import pytest

from chakravyuh.detect.train import ModelConfig
from chakravyuh.fidelity.utility import tstr_trtr
from tests.fixtures.factories import make_labelled_frame

_FAST = ModelConfig(xgb={"n_estimators": 50, "max_depth": 3, "learning_rate": 0.25})


def test_a_faithful_synthetic_copy_keeps_utility_close() -> None:
    real = make_labelled_frame(700, fraud_rate=0.2, seed=1)
    synth = make_labelled_frame(700, fraud_rate=0.2, seed=2)

    tstr, trtr = tstr_trtr(real, synth, cfg=_FAST)

    assert 0.0 <= tstr <= 1.0
    assert 0.0 <= trtr <= 1.0
    assert trtr - tstr < 0.25


@pytest.mark.slow
def test_label_shuffled_synth_has_a_large_utility_gap() -> None:
    real = make_labelled_frame(800, fraud_rate=0.2, seed=1)
    good = make_labelled_frame(800, fraud_rate=0.2, seed=2)
    broken = good.copy()
    broken["label"] = broken["label"].sample(frac=1.0, random_state=0).to_numpy()

    _, trtr = tstr_trtr(real, good, cfg=_FAST)
    tstr_broken, _ = tstr_trtr(real, broken, cfg=_FAST)

    assert trtr - tstr_broken > 0.2


def test_is_deterministic() -> None:
    real = make_labelled_frame(500, fraud_rate=0.2, seed=1)
    synth = make_labelled_frame(500, fraud_rate=0.2, seed=3)
    assert tstr_trtr(real, synth, cfg=_FAST) == tstr_trtr(real, synth, cfg=_FAST)

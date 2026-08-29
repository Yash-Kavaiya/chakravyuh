"""Downstream utility: train-on-synthetic-test-on-real vs train-on-real-test-on-real.

A synthetic batch is useful if a detector trained on it scores real transactions
almost as well as one trained on real data. Both detectors are evaluated on the
*same* real hold-out; the gap ``trtr - tstr`` is the utility cost.
"""

from __future__ import annotations

import pandas as pd

from chakravyuh.data.splits import temporal_split
from chakravyuh.detect.train import ModelConfig, train_detector

__all__ = ["tstr_trtr"]

_HOLDOUT_FRAC = 0.3


def tstr_trtr(
    real: pd.DataFrame,
    synth: pd.DataFrame,
    *,
    cfg: ModelConfig | None = None,
) -> tuple[float, float]:
    """Return ``(tstr_pr_auc, trtr_pr_auc)`` on a shared real hold-out."""

    cfg = cfg or ModelConfig()
    real_ordered = real.sort_values("timestamp", kind="stable").reset_index(drop=True)
    real_train, real_test = temporal_split(real_ordered, test_frac=_HOLDOUT_FRAC)

    trtr = train_detector(real_train, cfg=cfg).evaluate(real_test).pr_auc
    tstr = train_detector(synth, cfg=cfg).evaluate(real_test).pr_auc
    return float(tstr), float(trtr)

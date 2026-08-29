"""Slow: the headline baseline number on real IEEE-CIS.

Skipped unless the real dataset has been fetched (``chakra data prepare``).
Run with ``pytest -m slow``.
"""

from __future__ import annotations

import pytest

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.data.loaders import IeeeCisLoader
from chakravyuh.data.splits import temporal_split
from chakravyuh.data.unify import unify
from chakravyuh.detect.train import ModelConfig, train_detector

pytestmark = pytest.mark.slow

_RAW = PROJECT_ROOT / "data" / "raw" / "ieee_cis"


@pytest.mark.skipif(
    not (_RAW / "train_transaction.csv").exists(),
    reason="real IEEE-CIS not downloaded (run `chakra data prepare`)",
)
def test_baseline_pr_auc_clears_prevalence_on_ieee_cis() -> None:
    loader = IeeeCisLoader()
    unified = unify([loader.to_canonical(loader.load_raw(_RAW))])
    train_df, test_df = temporal_split(unified, test_frac=0.2)

    detector = train_detector(train_df, cfg=ModelConfig.load())
    metrics = detector.evaluate(test_df)

    assert metrics.prevalence < 0.06
    assert metrics.pr_auc > metrics.prevalence * 3
    assert metrics.recall_at_1pct_fpr > 0.1

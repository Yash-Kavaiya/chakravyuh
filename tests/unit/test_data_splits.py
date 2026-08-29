"""Tests for temporal splitting and the fixed-FPR threshold helper."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from chakravyuh.data.splits import temporal_split, threshold_at_fpr


def _timed_frame(n: int = 100) -> pd.DataFrame:
    start = pd.Timestamp("2026-01-01")
    return pd.DataFrame(
        {
            "txn_id": [f"t{i:04d}" for i in range(n)],
            "timestamp": [start + pd.Timedelta(hours=i) for i in range(n)],
            "amount": np.linspace(10, 1000, n),
        }
    )


class TestTemporalSplit:
    def test_train_is_strictly_before_test(self) -> None:
        train, test = temporal_split(_timed_frame(100), test_frac=0.2)
        assert train["timestamp"].max() <= test["timestamp"].min()

    def test_split_sizes_are_roughly_the_requested_fraction(self) -> None:
        train, test = temporal_split(_timed_frame(100), test_frac=0.25)
        assert 20 <= len(test) <= 30
        assert len(train) + len(test) == 100

    def test_unsorted_input_is_handled(self) -> None:
        df = _timed_frame(50).sample(frac=1.0, random_state=0).reset_index(drop=True)
        train, test = temporal_split(df, test_frac=0.2)
        assert train["timestamp"].max() <= test["timestamp"].min()

    def test_all_rows_sharing_the_boundary_timestamp_go_to_one_side(self) -> None:
        df = _timed_frame(20)
        df.loc[8:12, "timestamp"] = pd.Timestamp("2026-01-01 08:00:00")
        train, test = temporal_split(df, test_frac=0.5)
        overlap = set(train["timestamp"]) & set(test["timestamp"])
        assert not overlap

    def test_raises_when_a_side_would_be_empty(self) -> None:
        df = _timed_frame(10)
        df["timestamp"] = pd.Timestamp("2026-01-01")  # no temporal spread
        with pytest.raises(ValueError, match="empty"):
            temporal_split(df, test_frac=0.2)

    def test_returns_independent_copies(self) -> None:
        df = _timed_frame(20)
        train, _ = temporal_split(df, test_frac=0.2)
        train.loc[train.index[0], "amount"] = -999.0
        assert df["amount"].min() >= 0


class TestThresholdAtFpr:
    def test_one_percent_budget_on_uniform_negative_scores(self) -> None:
        y_true = np.array([0] * 100 + [1] * 20)
        neg_scores = np.linspace(0.0, 0.99, 100)
        pos_scores = np.full(20, 0.5)
        y_score = np.concatenate([neg_scores, pos_scores])

        thr = threshold_at_fpr(y_true, y_score, target_fpr=0.01)

        flagged_negatives = int((neg_scores >= thr).sum())
        assert flagged_negatives <= 1

    def test_zero_budget_flags_no_negative(self) -> None:
        y_true = np.array([0, 0, 0, 0, 1])
        y_score = np.array([0.1, 0.2, 0.3, 0.4, 0.9])
        thr = threshold_at_fpr(y_true, y_score, target_fpr=0.0)
        assert (y_score[:4] >= thr).sum() == 0

    def test_higher_budget_lets_more_negatives_through(self) -> None:
        rng = np.random.default_rng(0)
        y_true = np.array([0] * 500 + [1] * 50)
        y_score = np.concatenate([rng.uniform(0, 1, 500), rng.uniform(0.4, 1, 50)])
        strict = threshold_at_fpr(y_true, y_score, 0.01)
        loose = threshold_at_fpr(y_true, y_score, 0.10)
        assert loose < strict

    def test_raises_without_negatives(self) -> None:
        with pytest.raises(ValueError, match="negative"):
            threshold_at_fpr(np.array([1, 1, 1]), np.array([0.2, 0.3, 0.4]), 0.01)

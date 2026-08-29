"""Temporal train/test splitting and the fixed-false-positive-rate threshold.

Fraud evaluation must respect time: a model is only credible if it is tested on
transactions that occurred strictly after everything it trained on. And the
operating point is chosen by *recall at a fixed FPR budget*, not by a default 0.5.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
import pandas as pd

__all__ = ["temporal_split", "threshold_at_fpr"]


def temporal_split(
    df: pd.DataFrame,
    *,
    timestamp_col: str = "timestamp",
    test_frac: float = 0.2,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split ``df`` in time so that ``train[ts].max() <= test[ts].min()``.

    Rows sharing the boundary timestamp all fall on the test side. Raises
    ``ValueError`` if either side would be empty (e.g. no temporal spread).
    """

    if not 0.0 < test_frac < 1.0:
        raise ValueError(f"test_frac must be in (0, 1), got {test_frac}")

    ordered = df.sort_values(timestamp_col, kind="stable").reset_index(drop=True)
    n = len(ordered)
    cut_index = min(max(round(n * (1.0 - test_frac)), 1), n - 1)
    cut_ts = ordered[timestamp_col].iloc[cut_index]

    train_mask = ordered[timestamp_col] < cut_ts
    train = ordered.loc[train_mask].reset_index(drop=True)
    test = ordered.loc[~train_mask].reset_index(drop=True)

    if train.empty or test.empty:
        raise ValueError(
            "temporal_split produced an empty side — the data has no usable time spread"
        )
    return train.copy(), test.copy()


def threshold_at_fpr(
    y_true: npt.ArrayLike,
    y_score: npt.ArrayLike,
    target_fpr: float,
) -> float:
    """Return the score threshold whose false-positive rate is at most ``target_fpr``.

    Flag a transaction when ``score >= threshold``. The threshold is placed so that
    at most ``floor(target_fpr * n_negatives)`` genuine transactions are flagged.
    """

    truth = np.asarray(y_true)
    scores = np.asarray(y_score, dtype=float)
    negatives = scores[truth == 0]
    if negatives.size == 0:
        raise ValueError("threshold_at_fpr needs at least one negative sample")

    max_false_positives = int(target_fpr * negatives.size)  # floor, target_fpr >= 0
    negatives_desc = np.sort(negatives)[::-1]

    if max_false_positives <= 0:
        return float(np.nextafter(negatives_desc[0], np.inf))
    if max_false_positives >= negatives.size:
        return float(np.nextafter(negatives_desc[-1], -np.inf))

    higher = negatives_desc[max_false_positives - 1]
    lower = negatives_desc[max_false_positives]
    return float((higher + lower) / 2.0) if higher != lower else float(higher)

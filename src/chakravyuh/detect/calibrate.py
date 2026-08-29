"""Probability calibration and false-positive-budget threshold selection."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
from sklearn.isotonic import IsotonicRegression

from chakravyuh.data.splits import threshold_at_fpr

__all__ = ["IsotonicCalibrator", "pick_threshold"]


class IsotonicCalibrator:
    """Monotone mapping from raw model scores to calibrated probabilities."""

    def __init__(self) -> None:
        self._iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        self._fitted = False

    def fit(self, raw_scores: npt.ArrayLike, y_true: npt.ArrayLike) -> IsotonicCalibrator:
        self._iso.fit(np.asarray(raw_scores, dtype=float), np.asarray(y_true, dtype=float))
        self._fitted = True
        return self

    def predict(self, raw_scores: npt.ArrayLike) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("IsotonicCalibrator.predict called before fit")
        out = self._iso.predict(np.asarray(raw_scores, dtype=float))
        return np.asarray(np.clip(out, 0.0, 1.0), dtype=float)


def pick_threshold(y_true: npt.ArrayLike, y_score: npt.ArrayLike, fpr_budget: float) -> float:
    """The operating threshold that spends at most ``fpr_budget`` on false positives."""

    return threshold_at_fpr(y_true, y_score, fpr_budget)

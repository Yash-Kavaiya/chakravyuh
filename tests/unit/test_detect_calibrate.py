"""Tests for isotonic calibration and operating-point selection."""

from __future__ import annotations

import numpy as np

from chakravyuh.detect.calibrate import IsotonicCalibrator, pick_threshold


class TestIsotonicCalibrator:
    def test_makes_overconfident_scores_calibrated(self) -> None:
        rng = np.random.default_rng(0)
        true_p = rng.random(4000)
        y = (rng.random(4000) < true_p).astype(int)
        raw = np.clip(true_p * 1.4, 0, 1)  # inflated

        cal = IsotonicCalibrator().fit(raw, y)
        adjusted = cal.predict(raw)

        # calibrated mean should track the empirical positive rate far better
        assert abs(adjusted.mean() - y.mean()) < abs(raw.mean() - y.mean())
        assert adjusted.min() >= 0.0
        assert adjusted.max() <= 1.0

    def test_is_monotonic_in_the_raw_score(self) -> None:
        rng = np.random.default_rng(1)
        raw = rng.random(2000)
        y = (rng.random(2000) < raw).astype(int)
        cal = IsotonicCalibrator().fit(raw, y)

        grid = np.linspace(0, 1, 50)
        out = cal.predict(grid)
        assert np.all(np.diff(out) >= -1e-9)

    def test_clips_out_of_range_inputs(self) -> None:
        cal = IsotonicCalibrator().fit(np.array([0.2, 0.4, 0.6, 0.8]), np.array([0, 0, 1, 1]))
        assert 0.0 <= cal.predict(np.array([-5.0]))[0] <= 1.0
        assert 0.0 <= cal.predict(np.array([5.0]))[0] <= 1.0


class TestPickThreshold:
    def test_selects_the_point_that_spends_the_budget(self) -> None:
        y = np.array([0] * 200 + [1] * 50)
        rng = np.random.default_rng(2)
        s = np.concatenate([rng.beta(2, 8, 200), rng.beta(8, 2, 50)])
        thr = pick_threshold(y, s, fpr_budget=0.01)
        realised_fpr = (s[y == 0] >= thr).mean()
        assert realised_fpr <= 0.01 + 1e-9

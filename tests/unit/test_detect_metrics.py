"""Tests for the money-shot metric functions."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.metrics import average_precision_score

from chakravyuh.detect.metrics import (
    DetectorMetrics,
    evaluate,
    expected_calibration_error,
    per_class_recall,
    pr_auc,
    recall_at_fpr,
)


class TestPrAuc:
    def test_perfect_separation_is_one(self) -> None:
        y = np.array([0, 0, 0, 1, 1, 1])
        s = np.array([0.1, 0.2, 0.3, 0.7, 0.8, 0.9])
        assert pr_auc(y, s) == pytest.approx(1.0)

    def test_matches_sklearn_on_a_noisy_sample(self) -> None:
        rng = np.random.default_rng(0)
        y = (rng.random(400) < 0.2).astype(int)
        s = np.clip(0.2 * y + rng.normal(0, 0.3, 400) + 0.3, 0, 1)
        assert pr_auc(y, s) == pytest.approx(float(average_precision_score(y, s)), abs=1e-9)

    def test_uninformative_scores_approach_prevalence(self) -> None:
        rng = np.random.default_rng(1)
        y = (rng.random(5000) < 0.1).astype(int)
        s = rng.random(5000)
        assert pr_auc(y, s) == pytest.approx(0.1, abs=0.03)


class TestRecallAtFpr:
    def test_recall_when_budget_lets_the_right_negatives_through(self) -> None:
        # 10 negatives (scores 0..0.9), 4 positives (scores 0.55, 0.65, 0.75, 0.95)
        y = np.array([0] * 10 + [1, 1, 1, 1])
        s = np.array([i / 10 for i in range(10)] + [0.55, 0.65, 0.75, 0.95])
        # 10% FPR -> allow 1 negative >= threshold -> threshold between 0.9 and 0.8
        # positives >= threshold: 0.95 only -> recall 1/4
        assert recall_at_fpr(y, s, 0.10) == pytest.approx(0.25)

    def test_looser_budget_gives_at_least_as_much_recall(self) -> None:
        rng = np.random.default_rng(2)
        y = np.array([0] * 800 + [1] * 200)
        s = np.concatenate([rng.beta(2, 5, 800), rng.beta(5, 2, 200)])
        assert recall_at_fpr(y, s, 0.10) >= recall_at_fpr(y, s, 0.01)

    def test_no_positives_is_zero_recall(self) -> None:
        y = np.zeros(20, dtype=int)
        s = np.linspace(0, 1, 20)
        assert recall_at_fpr(y, s, 0.10) == 0.0


class TestPerClassRecall:
    def test_breaks_recall_down_by_attack_class(self) -> None:
        y = np.array([0] * 6 + [1, 1, 1, 1])
        s = np.array([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.9, 0.95, 0.2, 0.25])
        attack = np.array(["NONE"] * 6 + ["I1", "I1", "I3", "I3"])
        out = per_class_recall(y, s, attack, target_fpr=0.20)
        assert out["I1"] == pytest.approx(1.0)  # both I1 frauds score high
        assert out["I3"] == pytest.approx(0.0)  # both I3 frauds score low
        assert "NONE" not in out


class TestExpectedCalibrationError:
    def test_perfectly_calibrated_scores_are_near_zero(self) -> None:
        rng = np.random.default_rng(3)
        p = rng.random(20_000)
        y = (rng.random(20_000) < p).astype(int)
        assert expected_calibration_error(y, p, n_bins=10) < 0.02

    def test_systematically_overconfident_scores_have_positive_ece(self) -> None:
        rng = np.random.default_rng(4)
        true_p = rng.random(20_000) * 0.5
        y = (rng.random(20_000) < true_p).astype(int)
        reported = np.clip(true_p + 0.3, 0, 1)
        assert expected_calibration_error(y, reported, n_bins=10) > 0.2


class TestEvaluate:
    def test_returns_a_populated_metrics_model(self) -> None:
        rng = np.random.default_rng(5)
        y = np.array([0] * 900 + [1] * 100)
        s = np.concatenate([rng.beta(2, 6, 900), rng.beta(6, 2, 100)])
        attack = np.array(["NONE"] * 900 + ["I1"] * 60 + ["G1"] * 40)

        m = evaluate(y, s, attack_class=attack, fpr_budget=0.01)

        assert isinstance(m, DetectorMetrics)
        assert 0.0 <= m.pr_auc <= 1.0
        assert set(m.per_class_recall) == {"I1", "G1"}
        assert m.prevalence == pytest.approx(0.1)
        assert m.n == 1000

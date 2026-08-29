"""Tests for the statistical fidelity distances."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from chakravyuh.fidelity.statistical import (
    categorical_tvd,
    corr_diff,
    jsd_mean,
    statistical_report,
    wasserstein_amount,
)
from tests.fixtures.factories import make_txn_frame


def _frame(n: int, *, seed: int, amount_scale: float = 1.0, rail_cycle: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = make_txn_frame(n)
    df["amount"] = (rng.gamma(2.0, 300.0, n) * amount_scale).round(2) + 1.0
    df["txn_velocity_24h"] = rng.poisson(5.0, n)
    df["rail"] = np.where(np.arange(n) % rail_cycle == 0, "UPI", "IMPS")
    df["channel"] = rng.choice(["INTENT", "COLLECT", "QR"], n)
    return df


class TestCategoricalTvd:
    def test_identical_categoricals_score_zero(self) -> None:
        col = pd.Series(["a", "b", "a", "c", "b"] * 20)
        assert categorical_tvd(col, col.copy()) == 0.0

    def test_disjoint_categoricals_score_one(self) -> None:
        real = pd.Series(["a", "b", "c"] * 30)
        synth = pd.Series(["x", "y", "z"] * 30)
        assert categorical_tvd(real, synth) == pytest.approx(1.0)


class TestWassersteinAmount:
    def test_same_distribution_is_near_zero(self) -> None:
        a = _frame(800, seed=1)
        b = _frame(800, seed=2)
        assert wasserstein_amount(a, b) < 0.15

    def test_shifted_amounts_move_the_distance_up(self) -> None:
        a = _frame(400, seed=1)
        b = _frame(400, seed=1, amount_scale=4.0)
        assert wasserstein_amount(a, b) > wasserstein_amount(a, _frame(400, seed=3))


class TestJsdAndCorr:
    def test_jsd_is_near_zero_for_the_same_generator(self) -> None:
        assert jsd_mean(_frame(500, seed=1), _frame(500, seed=2)) < 0.15

    def test_jsd_rises_for_a_different_distribution(self) -> None:
        same = jsd_mean(_frame(500, seed=1), _frame(500, seed=2))
        diff = jsd_mean(_frame(500, seed=1), _frame(500, seed=2, amount_scale=6.0, rail_cycle=1))
        assert diff > same

    def test_corr_diff_is_small_when_structure_matches(self) -> None:
        assert corr_diff(_frame(600, seed=1), _frame(600, seed=2)) < 0.2


class TestStatisticalReport:
    def test_reports_the_four_headline_numbers(self) -> None:
        report = statistical_report(_frame(400, seed=1), _frame(400, seed=2))
        assert set(report) == {"tvd_mean", "wasserstein_amount", "jsd_mean", "corr_diff"}
        assert all(np.isfinite(v) for v in report.values())

    def test_identical_frames_score_near_zero_everywhere(self) -> None:
        frame = _frame(400, seed=5)
        report = statistical_report(frame, frame.copy())
        assert report["tvd_mean"] < 1e-9
        assert report["jsd_mean"] < 1e-6
        assert report["wasserstein_amount"] < 1e-6

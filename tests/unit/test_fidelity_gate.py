"""Tests for the fidelity gate: threshold logic and config loading."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from chakravyuh.fidelity.gate import FidelityConfig, assess_failures


def _metrics(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "statistical": {
            "tvd_mean": 0.04,
            "wasserstein_amount": 0.05,
            "jsd_mean": 0.05,
            "corr_diff": 0.03,
        },
        "discriminator_auc": 0.55,
        "utility_gap": 0.05,
        "privacy": {"dcr_p5": 0.4, "mia_auc": 0.52},
    }
    base.update(overrides)
    return base


class TestAssessFailures:
    def test_a_healthy_batch_has_no_failures(self) -> None:
        assert assess_failures(_metrics(), FidelityConfig()) == []

    def test_high_discriminator_auc_is_flagged(self) -> None:
        failures = assess_failures(_metrics(discriminator_auc=0.81), FidelityConfig())
        assert any("discriminator_auc" in f for f in failures)

    def test_large_utility_gap_is_flagged(self) -> None:
        failures = assess_failures(_metrics(utility_gap=0.4), FidelityConfig())
        assert any("utility_gap" in f for f in failures)

    def test_membership_inference_leak_is_flagged(self) -> None:
        leaky = _metrics(privacy={"dcr_p5": 0.0, "mia_auc": 0.9})
        failures = assess_failures(leaky, FidelityConfig())
        assert any("mia_auc" in f for f in failures)

    def test_a_strict_threshold_can_fail_an_otherwise_fine_batch(self) -> None:
        strict = FidelityConfig(tvd_mean_max=0.01)
        assert any("tvd_mean" in f for f in assess_failures(_metrics(), strict))


class TestConfigLoad:
    def test_defaults_match_the_plan(self) -> None:
        cfg = FidelityConfig()
        assert cfg.discriminator_auc_max == pytest.approx(0.62)
        assert cfg.tvd_mean_max == pytest.approx(0.10)
        assert cfg.utility_gap_max == pytest.approx(0.15)
        assert cfg.mia_auc_max == pytest.approx(0.60)

    def test_reads_the_fidelity_block_from_loop_yaml(self, tmp_path: Path) -> None:
        path = tmp_path / "loop.yaml"
        path.write_text("fidelity:\n  discriminator_auc_max: 0.7\n  tvd_mean_max: 0.2\n")
        cfg = FidelityConfig.load(path)
        assert cfg.discriminator_auc_max == pytest.approx(0.7)
        assert cfg.tvd_mean_max == pytest.approx(0.2)

    def test_missing_file_falls_back_to_defaults(self, tmp_path: Path) -> None:
        cfg = FidelityConfig.load(tmp_path / "nope.yaml")
        assert cfg.discriminator_auc_max == pytest.approx(0.62)

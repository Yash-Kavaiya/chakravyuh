"""The fidelity gate — run every probe, check thresholds, emit a ``FidelityReport``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from pydantic import BaseModel, ConfigDict

from chakravyuh.config import PROJECT_ROOT
from chakravyuh.detect.train import ModelConfig
from chakravyuh.fidelity.discriminator import discriminator_auc
from chakravyuh.fidelity.privacy import privacy_report
from chakravyuh.fidelity.statistical import statistical_report
from chakravyuh.fidelity.utility import tstr_trtr
from chakravyuh.schema.artifacts import FidelityReport

__all__ = ["FidelityConfig", "FidelityGate", "assess_failures"]


class FidelityConfig(BaseModel):
    """Gate thresholds — defaults from the plan, override in ``configs/loop.yaml``."""

    model_config = ConfigDict(extra="forbid")

    discriminator_auc_max: float = 0.62
    tvd_mean_max: float = 0.10
    jsd_mean_max: float = 0.15
    wasserstein_amount_max: float = 0.20
    utility_gap_max: float = 0.15
    mia_auc_max: float = 0.60
    dcr_p5_min: float = 0.0
    n_folds: int = 3
    random_state: int = 42
    run_utility: bool = True  # TSTR/TRTR trains two detectors — the loop turns it off
    run_privacy: bool = True

    @classmethod
    def load(cls, path: Path | None = None) -> FidelityConfig:
        path = path or (PROJECT_ROOT / "configs" / "loop.yaml")
        if not path.exists():
            return cls()
        data = yaml.safe_load(path.read_text()) or {}
        return cls.model_validate(data.get("fidelity", {}))

    def threshold_map(self) -> dict[str, float]:
        return {k: float(v) for k, v in self.model_dump().items() if k.endswith(("_max", "_min"))}


def assess_failures(metrics: dict[str, Any], cfg: FidelityConfig) -> list[str]:
    """List every threshold the measured metrics violate."""

    stat = metrics["statistical"]
    priv = metrics["privacy"]
    checks: list[tuple[bool, str]] = [
        (
            stat["tvd_mean"] > cfg.tvd_mean_max,
            f"tvd_mean {stat['tvd_mean']:.3f} > {cfg.tvd_mean_max}",
        ),
        (
            stat["jsd_mean"] > cfg.jsd_mean_max,
            f"jsd_mean {stat['jsd_mean']:.3f} > {cfg.jsd_mean_max}",
        ),
        (
            stat["wasserstein_amount"] > cfg.wasserstein_amount_max,
            f"wasserstein_amount {stat['wasserstein_amount']:.3f} > {cfg.wasserstein_amount_max}",
        ),
        (
            metrics["discriminator_auc"] > cfg.discriminator_auc_max,
            f"discriminator_auc {metrics['discriminator_auc']:.3f} > {cfg.discriminator_auc_max}",
        ),
        (
            metrics["utility_gap"] > cfg.utility_gap_max,
            f"utility_gap {metrics['utility_gap']:.3f} > {cfg.utility_gap_max}",
        ),
        (priv["mia_auc"] > cfg.mia_auc_max, f"mia_auc {priv['mia_auc']:.3f} > {cfg.mia_auc_max}"),
        (
            priv["dcr_p5"] < cfg.dcr_p5_min,
            f"dcr_p5 {priv['dcr_p5']:.3f} < {cfg.dcr_p5_min}",
        ),
    ]
    return [message for failed, message in checks if failed]


class FidelityGate:
    def __init__(
        self, cfg: FidelityConfig | None = None, *, utility_cfg: ModelConfig | None = None
    ) -> None:
        self.cfg = cfg or FidelityConfig()
        self.utility_cfg = utility_cfg

    def evaluate(
        self, real: pd.DataFrame, synth: pd.DataFrame, *, batch_id: str, round_id: int
    ) -> FidelityReport:
        stat = statistical_report(real, synth)
        disc = discriminator_auc(
            real, synth, n_folds=self.cfg.n_folds, random_state=self.cfg.random_state
        )
        tstr, trtr = (
            tstr_trtr(real, synth, cfg=self.utility_cfg) if self.cfg.run_utility else (1.0, 1.0)
        )
        priv = (
            privacy_report(real, synth, random_state=self.cfg.random_state)
            if self.cfg.run_privacy
            else {"dcr_p5": 1.0, "mia_auc": 0.5}
        )

        metrics = {
            "statistical": stat,
            "discriminator_auc": disc,
            "utility_gap": trtr - tstr,
            "privacy": priv,
        }
        failures = assess_failures(metrics, self.cfg)

        return FidelityReport(
            report_id=f"fid_{batch_id}_r{round_id:03d}",
            batch_id=batch_id,
            round_id=round_id,
            statistical=stat,
            discriminator_auc=disc,
            tstr_pr_auc=tstr,
            trtr_pr_auc=trtr,
            utility_gap=trtr - tstr,
            privacy=priv,
            thresholds=self.cfg.threshold_map(),
            passed=not failures,
            failures=failures,
        )

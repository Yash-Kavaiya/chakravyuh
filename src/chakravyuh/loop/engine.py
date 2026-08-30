"""``ClosedLoopEngine`` — run the rounds, write the metrics log, snapshot provenance."""

from __future__ import annotations

import hashlib
import subprocess

from chakravyuh.loop.context import RoundContext
from chakravyuh.loop.metricslog import MetricsLog, RunMeta
from chakravyuh.loop.phases import arbitrate, defend, generate, identify
from chakravyuh.schema.artifacts import RoundMetrics

__all__ = ["ClosedLoopEngine"]


def _git_sha() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):  # pragma: no cover
        return ""


class ClosedLoopEngine:
    def __init__(self, ctx: RoundContext) -> None:
        self.ctx = ctx

    def run(self, n_rounds: int) -> list[RoundMetrics]:
        log = MetricsLog(self.ctx.out_dir / f"{self.ctx.run_id}.jsonl")
        results: list[RoundMetrics] = []

        for round_id in range(n_rounds):
            focus = identify(self.ctx, round_id)
            fidelity_pass_rate = generate(self.ctx, round_id, focus)
            defended = defend(self.ctx, round_id)
            metrics = arbitrate(self.ctx, round_id, defended, focus, fidelity_pass_rate)
            log.append(metrics)
            results.append(metrics)

        config_hash = hashlib.sha256(self.ctx.cfg.model_dump_json().encode("utf-8")).hexdigest()[
            :12
        ]
        log.write_meta(
            RunMeta(
                run_id=self.ctx.run_id,
                git_sha=_git_sha(),
                config_hash=config_hash,
                seed=self.ctx.seed,
                n_rounds=n_rounds,
                dataset_rows=len(self.ctx.real),
                agent_modes=dict(self.ctx.agent_modes),
                created_at=self.ctx.clock(0),
            )
        )
        return results

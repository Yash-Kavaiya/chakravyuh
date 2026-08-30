"""The evasion engine — probe the deployed detector, mutate what it catches.

For each focus vector the engine generates a fraud batch, scores it, then tries a
handful of random operator chains looking for the one that slips the most rows
under the calibrated threshold. The rows that evade become the retraining
curriculum.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.spec import attack_class_of, spec_from_vector
from chakravyuh.redteam.curriculum import build_curriculum
from chakravyuh.redteam.mutations import OPERATORS, MutationOp, apply_sequence
from chakravyuh.schema.artifacts import EvasionResult, SurvivingVariant
from chakravyuh.schema.enums import AttackClass
from chakravyuh.schema.genome import AttackVector
from chakravyuh.schema.records import validate_records

__all__ = ["EvasionContext", "EvasionEngine", "Scorer"]


class Scorer(Protocol):
    """The slice of a detector the engine needs: calibrated scores + an operating point."""

    threshold: float

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray: ...


@dataclass
class EvasionContext:
    round_id: int = 0
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))
    out_root: Path | None = None
    n_per_vector: int = 400
    attempts: int = 5
    max_ops: int = 3


class EvasionEngine:
    def __init__(self, operators: list[MutationOp] | None = None) -> None:
        self.operators = operators or list(OPERATORS.values())

    def probe(self, detector: Scorer, fraud: pd.DataFrame) -> np.ndarray:
        """Calibrated scores for a fraud frame."""

        return detector.predict_proba(fraud)

    def _pick_ops(self, rng: np.random.Generator, max_ops: int) -> list[str]:
        k = min(int(rng.integers(1, max_ops + 1)), len(self.operators))
        idx = rng.choice(len(self.operators), size=k, replace=False)
        return [self.operators[i].name for i in sorted(idx)]

    def run(
        self, detector: Scorer, vectors: list[AttackVector], ctx: EvasionContext
    ) -> EvasionResult:
        rng = ctx.rng
        probes = 0
        evaded = 0
        survivors: list[SurvivingVariant] = []
        by_class: dict[AttackClass, float] = {}
        evasive_frames: list[pd.DataFrame] = []
        parents: list[str] = []

        for vector in vectors:
            seed = int(rng.integers(0, 2**31))
            spec = spec_from_vector(vector, n_records=ctx.n_per_vector, seed=seed)
            batch = assemble_batch(vector, spec, rng=np.random.default_rng(seed))
            fraud = batch.records[batch.records["label"].astype(str) == "FRAUD"].reset_index(
                drop=True
            )
            if fraud.empty:
                continue
            probes += len(fraud)

            base_missed = self.probe(detector, fraud) < detector.threshold
            best_mask = base_missed
            best_names: list[str] = []
            best_frame = fraud
            best_scores = self.probe(detector, fraud)

            for _ in range(ctx.attempts):
                names = self._pick_ops(rng, ctx.max_ops)
                mutated = validate_records(apply_sequence(fraud, names, rng)[0])
                scores = self.probe(detector, mutated)
                missed = scores < detector.threshold
                if int(missed.sum()) > int(best_mask.sum()):
                    best_mask, best_names, best_frame, best_scores = missed, names, mutated, scores

            count = int(best_mask.sum())
            evaded += count
            by_class[attack_class_of(vector)] = count / len(fraud)

            newly = np.asarray(best_mask) & ~np.asarray(base_missed)
            if newly.any():
                survivors.append(
                    SurvivingVariant(
                        parent_vector_id=vector.vector_id,
                        mutations=best_names,
                        n_samples=int(newly.sum()),
                        mean_score=float(np.asarray(best_scores)[newly].mean()),
                    )
                )
            if count:
                evasive_frames.append(best_frame.loc[np.asarray(best_mask)])
                parents.append(vector.vector_id)

        curriculum_batch_id: str | None = None
        if evasive_frames and ctx.out_root is not None:
            combined = pd.concat(evasive_frames, ignore_index=True)
            curriculum_batch_id = build_curriculum(
                combined, round_id=ctx.round_id, out_root=ctx.out_root, parent_vector_ids=parents
            ).batch_id

        return EvasionResult(
            round_id=ctx.round_id,
            probes=probes,
            survivors=survivors,
            evasion_rate=(evaded / probes) if probes else 0.0,
            by_class=by_class,
            curriculum_batch_id=curriculum_batch_id,
        )

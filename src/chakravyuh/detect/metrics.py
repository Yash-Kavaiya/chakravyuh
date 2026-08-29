"""Evaluation metrics judges (and the loop scoreboard) respect.

PR-AUC not ROC-AUC; recall at a fixed FPR budget, not at threshold 0.5; a
per-attack-class breakdown; and calibration error. Every operating point is
chosen with :func:`chakravyuh.data.splits.threshold_at_fpr`.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
from pydantic import BaseModel, ConfigDict, Field
from sklearn.metrics import average_precision_score

from chakravyuh.data.splits import threshold_at_fpr

__all__ = [
    "DetectorMetrics",
    "evaluate",
    "expected_calibration_error",
    "per_class_recall",
    "pr_auc",
    "recall_at_fpr",
]


def pr_auc(y_true: npt.ArrayLike, y_score: npt.ArrayLike) -> float:
    """Area under the precision-recall curve (average precision)."""

    return float(average_precision_score(np.asarray(y_true), np.asarray(y_score)))


def recall_at_fpr(y_true: npt.ArrayLike, y_score: npt.ArrayLike, target_fpr: float) -> float:
    """Recall (TPR) when the threshold is set to spend exactly ``target_fpr``."""

    truth = np.asarray(y_true)
    scores = np.asarray(y_score, dtype=float)
    positives = scores[truth == 1]
    if positives.size == 0:
        return 0.0
    threshold = threshold_at_fpr(truth, scores, target_fpr)
    return float((positives >= threshold).mean())


def per_class_recall(
    y_true: npt.ArrayLike,
    y_score: npt.ArrayLike,
    attack_class: npt.ArrayLike,
    target_fpr: float,
) -> dict[str, float]:
    """Recall at ``target_fpr`` for each fraud ``attack_class`` present."""

    truth = np.asarray(y_true)
    scores = np.asarray(y_score, dtype=float)
    classes = np.asarray(attack_class).astype(str)
    threshold = threshold_at_fpr(truth, scores, target_fpr)

    out: dict[str, float] = {}
    for cls in sorted(set(classes[truth == 1])):
        mask = (truth == 1) & (classes == cls)
        out[cls] = float((scores[mask] >= threshold).mean())
    return out


def expected_calibration_error(
    y_true: npt.ArrayLike, y_prob: npt.ArrayLike, n_bins: int = 10
) -> float:
    """Equal-width binned |accuracy - confidence|, weighted by bin population."""

    truth = np.asarray(y_true, dtype=float)
    prob = np.asarray(y_prob, dtype=float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bin_of = np.clip(np.digitize(prob, edges[1:-1]), 0, n_bins - 1)

    total = prob.size
    error = 0.0
    for b in range(n_bins):
        in_bin = bin_of == b
        count = int(in_bin.sum())
        if count:
            error += (count / total) * abs(truth[in_bin].mean() - prob[in_bin].mean())
    return float(error)


class DetectorMetrics(BaseModel):
    """A full evaluation of a detector on one labelled set."""

    model_config = ConfigDict(extra="forbid")

    n: int = Field(ge=0)
    prevalence: float = Field(ge=0.0, le=1.0)
    pr_auc: float = Field(ge=0.0, le=1.0)
    recall_at_1pct_fpr: float = Field(ge=0.0, le=1.0)
    recall_at_0p1pct_fpr: float = Field(ge=0.0, le=1.0)
    per_class_recall: dict[str, float] = Field(default_factory=dict)
    ece: float = Field(ge=0.0, le=1.0)
    threshold_at_budget: float
    fpr_budget: float = Field(ge=0.0, le=1.0)


def evaluate(
    y_true: npt.ArrayLike,
    y_score: npt.ArrayLike,
    *,
    attack_class: npt.ArrayLike | None = None,
    fpr_budget: float = 0.01,
    ece_bins: int = 10,
) -> DetectorMetrics:
    """Compute the full :class:`DetectorMetrics` for a set of scores."""

    truth = np.asarray(y_true)
    scores = np.asarray(y_score, dtype=float)
    per_class = (
        per_class_recall(truth, scores, attack_class, fpr_budget)
        if attack_class is not None
        else {}
    )
    return DetectorMetrics(
        n=int(truth.size),
        prevalence=float(truth.mean()),
        pr_auc=pr_auc(truth, scores),
        recall_at_1pct_fpr=recall_at_fpr(truth, scores, 0.01),
        recall_at_0p1pct_fpr=recall_at_fpr(truth, scores, 0.001),
        per_class_recall=per_class,
        ece=expected_calibration_error(truth, scores, ece_bins),
        threshold_at_budget=threshold_at_fpr(truth, scores, fpr_budget),
        fpr_budget=fpr_budget,
    )

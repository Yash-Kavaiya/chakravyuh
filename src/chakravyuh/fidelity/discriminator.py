"""Real-vs-synthetic discriminability.

Train a gradient-boosted classifier to tell real records from synthetic ones
under cross-validation. AUC ≈ 0.5 means the batch is indistinguishable; AUC → 1
means the generator leaves obvious tells.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from xgboost import XGBClassifier

from chakravyuh.fidelity.statistical import _CATEGORICAL, _NUMERIC

__all__ = ["discriminator_auc"]

_MISSING = -1.0


def _categories(*frames: pd.DataFrame) -> dict[str, list[str]]:
    cats: dict[str, list[str]] = {}
    for column in _CATEGORICAL:
        seen: set[str] = set()
        for frame in frames:
            if column in frame.columns:
                seen |= set(frame[column].astype("string").dropna().unique())
        if seen:
            cats[column] = sorted(seen)
    return cats


def _encode(df: pd.DataFrame, categories: dict[str, list[str]]) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    for column in _NUMERIC:
        if column in df.columns:
            out[column] = pd.to_numeric(df[column], errors="coerce").fillna(_MISSING)
    for column, values in categories.items():
        col = (
            df[column].astype("string").fillna("<NA>")
            if column in df.columns
            else pd.Series("<NA>", index=df.index)
        )
        for value in values:
            out[f"{column}={value}"] = (col == value).astype(float)
    return out


def discriminator_auc(
    real: pd.DataFrame,
    synth: pd.DataFrame,
    *,
    n_folds: int = 3,
    random_state: int = 42,
) -> float:
    """Mean cross-validated ROC-AUC of a real (0) vs synthetic (1) classifier."""

    categories = _categories(real, synth)
    x = _encode(pd.concat([real, synth], ignore_index=True), categories).to_numpy(dtype="float32")
    y = np.array([0] * len(real) + [1] * len(synth))

    folds = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=random_state)
    aucs: list[float] = []
    for train_idx, test_idx in folds.split(x, y):
        clf = XGBClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.1,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=random_state,
            n_jobs=1,
            tree_method="hist",
            eval_metric="logloss",
        )
        clf.fit(x[train_idx], y[train_idx])
        proba = clf.predict_proba(x[test_idx])[:, 1]
        aucs.append(float(roc_auc_score(y[test_idx], proba)))
    return float(np.clip(np.mean(aucs), 0.0, 1.0))

"""Privacy probes.

``dcr_p5`` — the 5th-percentile distance from a synthetic row to its closest real
row (0 means the batch reproduces real records). ``mia_auc`` — a membership
inference proxy: can an attacker tell synthetic rows from a genuine real holdout
by their closeness to a real reference half? 0.5 is safe.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from chakravyuh.fidelity.discriminator import _categories
from chakravyuh.fidelity.statistical import _NUMERIC

__all__ = ["privacy_report"]

_MISSING = -1.0


class _Encoder:
    """Scale numerics and one-hot categoricals with state fitted on one frame."""

    def __init__(self, reference: pd.DataFrame) -> None:
        self.numeric = [c for c in _NUMERIC if c in reference.columns]
        self.categories = _categories(reference)
        self._scaler = StandardScaler().fit(self._numeric_block(reference))

    def _numeric_block(self, df: pd.DataFrame) -> np.ndarray:
        block = df.reindex(columns=self.numeric).apply(pd.to_numeric, errors="coerce")
        return np.asarray(block.fillna(_MISSING).to_numpy(), dtype=float)

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        parts = [self._scaler.transform(self._numeric_block(df))]
        for column, values in self.categories.items():
            col = (
                df[column].astype("string").fillna("<NA>")
                if column in df.columns
                else pd.Series("<NA>", index=df.index)
            )
            parts.extend((col == value).astype(float).to_numpy().reshape(-1, 1) for value in values)
        return np.hstack(parts)


def _closest_distances(query: np.ndarray, reference: np.ndarray) -> np.ndarray:
    nn = NearestNeighbors(n_neighbors=1).fit(reference)
    distances, _ = nn.kneighbors(query)
    return np.asarray(distances, dtype=float).ravel()


def privacy_report(
    real: pd.DataFrame, synth: pd.DataFrame, *, random_state: int = 42
) -> dict[str, float]:
    """``{dcr_p5, mia_auc}`` for :class:`FidelityReport.privacy`."""

    encoder = _Encoder(real)
    real_x = encoder.transform(real)
    synth_x = encoder.transform(synth)

    dcr = _closest_distances(synth_x, real_x)
    dcr_p5 = float(np.percentile(dcr, 5))

    rng = np.random.default_rng(random_state)
    order = rng.permutation(len(real))
    half = len(real) // 2
    reference_x = real_x[order[:half]]
    holdout_x = real_x[order[half:]]

    d_synth = _closest_distances(synth_x, reference_x)
    d_holdout = _closest_distances(holdout_x, reference_x)
    scores = -np.concatenate([d_synth, d_holdout])  # closer -> more "member-like"
    labels = np.concatenate([np.ones(len(d_synth)), np.zeros(len(d_holdout))])
    mia_auc = float(np.clip(roc_auc_score(labels, scores), 0.0, 1.0))

    return {"dcr_p5": dcr_p5, "mia_auc": mia_auc}

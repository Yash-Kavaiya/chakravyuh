"""Distributional distances between a real reference and a synthetic batch.

Compared on shared *feature* columns only — identifiers, timestamp and the
labels are excluded (a batch deliberately over-represents fraud). Every number
is oriented so that 0 means "indistinguishable".
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon
from scipy.stats import wasserstein_distance

__all__ = [
    "categorical_tvd",
    "corr_diff",
    "jsd_mean",
    "statistical_report",
    "wasserstein_amount",
]

_CATEGORICAL = (
    "rail",
    "channel",
    "auth_type",
    "device_os",
    "payer_bank",
    "payee_bank",
    "mcc",
    "is_new_payee",
    "threeds_flag",
)
_NUMERIC = (
    "amount",
    "geo_lat",
    "geo_long",
    "payee_account_age_days",
    "txn_velocity_1h",
    "txn_velocity_24h",
    "payer_dormancy_days",
    "session_behavior_score",
    "beneficiary_fanin_24h",
    "hop_index",
)
_JSD_BINS = 20


def _num(series: pd.Series) -> np.ndarray:
    return pd.to_numeric(series, errors="coerce").dropna().to_numpy(dtype=float)


def _cat_probs(real: pd.Series, synth: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    r = real.astype("string").fillna("<NA>").value_counts(normalize=True)
    s = synth.astype("string").fillna("<NA>").value_counts(normalize=True)
    cats = r.index.union(s.index)
    return r.reindex(cats, fill_value=0.0).to_numpy(), s.reindex(cats, fill_value=0.0).to_numpy()


def categorical_tvd(real: pd.Series, synth: pd.Series) -> float:
    """Total-variation distance between two categorical columns, in ``[0, 1]``."""

    pr, ps = _cat_probs(real, synth)
    return float(0.5 * np.abs(pr - ps).sum())


def _divergence(pr: np.ndarray, ps: np.ndarray) -> float:
    distance = jensenshannon(pr, ps, base=2)
    return float(distance**2) if np.isfinite(distance) else 0.0


def _numeric_jsd(real: pd.Series, synth: pd.Series) -> float:
    r, s = _num(real), _num(synth)
    if r.size == 0 or s.size == 0:
        return 0.0
    combined = np.concatenate([r, s])
    lo, hi = float(combined.min()), float(combined.max())
    if hi <= lo:
        return 0.0
    edges = np.linspace(lo, hi, _JSD_BINS + 1)
    pr = np.histogram(r, bins=edges)[0].astype(float)
    ps = np.histogram(s, bins=edges)[0].astype(float)
    return _divergence(pr / pr.sum(), ps / ps.sum())


def _present(*frames: pd.DataFrame, column: str) -> bool:
    return all(column in f.columns for f in frames)


def wasserstein_amount(real: pd.DataFrame, synth: pd.DataFrame) -> float:
    """Earth-mover distance on ``amount``, normalised by the real standard deviation."""

    r, s = _num(real["amount"]), _num(synth["amount"])
    if r.size == 0 or s.size == 0:
        return 0.0
    scale = float(np.std(r)) or 1.0
    return float(wasserstein_distance(r, s) / scale)


def jsd_mean(real: pd.DataFrame, synth: pd.DataFrame) -> float:
    """Mean Jensen-Shannon divergence over every shared feature column."""

    values: list[float] = []
    for column in _NUMERIC:
        if _present(real, synth, column=column):
            values.append(_numeric_jsd(real[column], synth[column]))
    for column in _CATEGORICAL:
        if _present(real, synth, column=column):
            values.append(_divergence(*_cat_probs(real[column], synth[column])))
    return float(np.mean(values)) if values else 0.0


def corr_diff(real: pd.DataFrame, synth: pd.DataFrame) -> float:
    """Mean absolute difference of the numeric Pearson correlation matrices."""

    cols = [c for c in _NUMERIC if _present(real, synth, column=c)]
    if len(cols) < 2:  # noqa: PLR2004 - correlation needs a pair
        return 0.0
    r = real[cols].apply(pd.to_numeric, errors="coerce").corr().to_numpy()
    s = synth[cols].apply(pd.to_numeric, errors="coerce").corr().to_numpy()
    mask = np.isfinite(r) & np.isfinite(s)
    return float(np.abs(r[mask] - s[mask]).mean()) if mask.any() else 0.0


def _tvd_mean(real: pd.DataFrame, synth: pd.DataFrame) -> float:
    values = [
        categorical_tvd(real[c], synth[c]) for c in _CATEGORICAL if _present(real, synth, column=c)
    ]
    return float(np.mean(values)) if values else 0.0


def statistical_report(real: pd.DataFrame, synth: pd.DataFrame) -> dict[str, float]:
    """The four headline distances recorded in ``FidelityReport.statistical``."""

    return {
        "tvd_mean": _tvd_mean(real, synth),
        "wasserstein_amount": wasserstein_amount(real, synth),
        "jsd_mean": jsd_mean(real, synth),
        "corr_diff": corr_diff(real, synth),
    }

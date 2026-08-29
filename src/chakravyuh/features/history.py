"""Past-only behavioural features derived from transaction history.

Velocity, dormancy, beneficiary fan-in and the new-payee flag — the signals that
Part A's attack signatures point at. Everything is computed strictly backward in
time; ``fit`` retains training rows so a later frame can be scored against them.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.features.base import FeatureTransformer

__all__ = ["HistoricalFeatures"]

_HOUR = pd.Timedelta(hours=1)
_DAY = pd.Timedelta(hours=24)
_HISTORY_COLS = ["txn_id", "timestamp", "payer_vpa_hash", "payee_vpa_hash"]


def _iter_groups(keys: np.ndarray) -> list[tuple[object, np.ndarray]]:
    positions = np.arange(keys.size)
    groups: list[tuple[object, np.ndarray]] = []
    for key in pd.unique(keys):
        if key is None or (isinstance(key, float) and np.isnan(key)):
            continue
        groups.append((key, positions[keys == key]))
    return groups


def _prior_count(ts: np.ndarray, keys: np.ndarray, window: pd.Timedelta) -> np.ndarray:
    """Count earlier rows in the same group within ``(t - window, t)``."""

    out = np.zeros(ts.size, dtype="int64")
    delta = np.timedelta64(window)
    for _key, idx in _iter_groups(keys):
        times = ts[idx]  # globally sorted -> ascending within the group
        upper = np.searchsorted(times, times, side="left")
        lower = np.searchsorted(times, times - delta, side="right")
        out[idx] = upper - lower
    return out


def _days_since_previous(ts: np.ndarray, keys: np.ndarray) -> np.ndarray:
    out = np.full(ts.size, np.nan, dtype="float64")
    for _key, idx in _iter_groups(keys):
        times = ts[idx]
        if times.size <= 1:  # no previous transaction for this payer
            continue
        gaps = (times[1:] - times[:-1]) / np.timedelta64(1, "D")
        out[idx[1:]] = np.floor(gaps)
    return out


def _prior_distinct(
    ts: np.ndarray, group: np.ndarray, value: np.ndarray, window: pd.Timedelta
) -> np.ndarray:
    out = np.zeros(ts.size, dtype="int64")
    delta = np.timedelta64(window)
    for _key, idx in _iter_groups(group):
        times = ts[idx]
        values = value[idx]
        for j in range(times.size):
            prior = (times < times[j]) & (times > times[j] - delta)
            out[idx[j]] = len(set(values[prior].tolist()))
    return out


def _is_new_pair(payer: np.ndarray, payee: np.ndarray) -> np.ndarray:
    seen: set[tuple[object, object]] = set()
    out = np.empty(payer.size, dtype=bool)
    for i in range(payer.size):
        key = (payer[i], payee[i])
        out[i] = key not in seen
        seen.add(key)
    return out


class HistoricalFeatures(FeatureTransformer):
    name = "history"
    produces = (
        "txn_velocity_1h",
        "txn_velocity_24h",
        "payer_dormancy_days",
        "beneficiary_fanin_24h",
        "is_new_payee",
    )

    def __init__(self) -> None:
        self._history = pd.DataFrame(columns=_HISTORY_COLS)

    def fit(self, train: pd.DataFrame) -> HistoricalFeatures:
        self._history = train.loc[:, _HISTORY_COLS].copy()
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        combined = pd.concat(
            [self._history, df.loc[:, _HISTORY_COLS]], ignore_index=True
        ).drop_duplicates("txn_id", keep="last")
        combined["timestamp"] = pd.to_datetime(combined["timestamp"])
        combined = combined.sort_values("timestamp", kind="stable").reset_index(drop=True)

        ts = combined["timestamp"].to_numpy()
        payer = combined["payer_vpa_hash"].to_numpy(dtype=object)
        payee = combined["payee_vpa_hash"].to_numpy(dtype=object)

        computed = pd.DataFrame(
            {
                "txn_velocity_1h": _prior_count(ts, payer, _HOUR),
                "txn_velocity_24h": _prior_count(ts, payer, _DAY),
                "payer_dormancy_days": _days_since_previous(ts, payer),
                "beneficiary_fanin_24h": _prior_distinct(ts, payee, payer, _DAY),
                "is_new_payee": _is_new_pair(payer, payee),
            },
            index=combined["txn_id"],
        )

        result = df.copy()
        for column in self.produces:
            result[column] = result["txn_id"].map(computed[column])
        return result

"""Deterministic factories for canonical transaction rows and frames.

Test-only. Keeps every test that needs a valid record from re-declaring 28 fields.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from chakravyuh.schema.enums import AttackClass, AuthType, Channel, Label, Rail

_BASE_ROW: dict[str, Any] = {
    "txn_id": "txn_0000",
    "timestamp": pd.Timestamp("2026-01-15 10:30:00"),
    "rail": Rail.UPI,
    "channel": Channel.INTENT,
    "amount": 1250.0,
    "payer_vpa_hash": "a3f8e1c2d5",
    "payee_vpa_hash": "b7d4f9a012",
    "payer_bank": "HDFC",
    "payee_bank": "SBIN",
    "mcc": "5411",
    "payer_device_id": "dev_88fa2c",
    "device_os": "android",
    "ip_hash": "ip_2c7d91",
    "geo_lat": 19.0760,
    "geo_long": 72.8777,
    "is_new_payee": False,
    "payee_account_age_days": 420,
    "txn_velocity_1h": 1,
    "txn_velocity_24h": 5,
    "payer_dormancy_days": 0,
    "mandate_id": None,
    "auth_type": AuthType.PIN,
    "threeds_flag": False,
    "session_behavior_score": 0.12,
    "beneficiary_fanin_24h": 2,
    "hop_index": 0,
    "label": Label.LEGIT,
    "attack_class": AttackClass.NONE,
}


def make_txn_row(**overrides: Any) -> dict[str, Any]:
    """Return one canonical transaction row as a plain dict."""

    row = dict(_BASE_ROW)
    row.update(overrides)
    return row


def make_txn_frame(n: int = 8, **overrides: Any) -> pd.DataFrame:
    """Return an ``n``-row canonical frame with unique ``txn_id``s.

    ``overrides`` are applied to every row (handy for ``label=Label.FRAUD`` etc.).
    """

    rows = [make_txn_row(txn_id=f"txn_{i:04d}", **overrides) for i in range(n)]
    return pd.DataFrame(rows)


def make_labelled_frame(n: int = 400, *, fraud_rate: float = 0.15, seed: int = 0) -> pd.DataFrame:
    """A learnable canonical frame: fraud correlates with large amounts and bursts.

    For training/eval tests that need a real signal and frauds in every temporal slice.
    """

    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2026-01-01", periods=n, freq="9min")
    payers = rng.choice([f"P{i}" for i in range(max(n // 4, 1))], n)
    is_fraud = rng.random(n) < fraud_rate
    amount = np.where(is_fraud, rng.gamma(3.0, 900.0, n), rng.gamma(2.0, 120.0, n)) + 1.0

    rows = [
        make_txn_row(
            txn_id=f"L{i:04d}",
            timestamp=timestamps[i],
            payer_vpa_hash=str(payers[i]),
            payee_vpa_hash=f"Q{rng.integers(0, max(n // 3, 1))}",
            amount=float(amount[i]),
            rail=Rail.UPI if i % 2 else Rail.CARD,
            channel=Channel.INTENT if i % 2 else Channel.CNP,
            label=Label.FRAUD if is_fraud[i] else Label.LEGIT,
            attack_class=AttackClass.I1 if is_fraud[i] else AttackClass.NONE,
        )
        for i in range(n)
    ]
    return pd.DataFrame(rows)

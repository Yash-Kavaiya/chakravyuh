"""Deterministic factories for canonical transaction rows and frames.

Test-only. Keeps every test that needs a valid record from re-declaring 28 fields.
"""

from __future__ import annotations

from typing import Any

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

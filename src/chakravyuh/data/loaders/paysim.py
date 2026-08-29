"""PaySim — simulated mobile-money transfers, the closest public analogue to UPI rails.

The ``oldbalance*`` / ``newbalance*`` columns leak the label and are **never mapped**.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from chakravyuh.data.loaders.base import SourceLoader, hash_id

_REFERENCE = pd.Timestamp("2025-01-01")

# PaySim transaction type -> (rail, channel). Best-effort analogues.
_TYPE_MAP: dict[str, tuple[str, str]] = {
    "PAYMENT": ("UPI", "INTENT"),
    "TRANSFER": ("IMPS", "INTENT"),
    "CASH_OUT": ("AEPS", "POS"),
    "DEBIT": ("CARD", "POS"),
    "CASH_IN": ("UPI", "COLLECT"),
}
_DEFAULT_RAIL_CHANNEL = ("UPI", "INTENT")

__all__ = ["PaysimLoader"]


class PaysimLoader(SourceLoader):
    key = "paysim"

    def load_raw(self, path: Path) -> pd.DataFrame:
        path = Path(path)
        if path.is_dir():
            return pd.read_csv(next(path.glob("*.csv")))
        return pd.read_csv(path)

    def to_canonical(self, raw: pd.DataFrame) -> pd.DataFrame:
        raw = raw.reset_index(drop=True)
        raw = raw.loc[raw["amount"] > 0].reset_index(drop=True)
        n = len(raw)
        is_fraud = raw["isFraud"].astype(int) == 1
        rail_channel = raw["type"].map(lambda t: _TYPE_MAP.get(str(t), _DEFAULT_RAIL_CHANNEL))

        mapping: dict[str, Any] = {
            "txn_id": pd.Series([f"paysim_{i}" for i in range(n)]),
            "timestamp": _REFERENCE + pd.to_timedelta(raw["step"].astype("int64"), unit="h"),
            "rail": rail_channel.map(lambda rc: rc[0]),
            "channel": rail_channel.map(lambda rc: rc[1]),
            "amount": raw["amount"].astype(float),
            "payer_vpa_hash": raw["nameOrig"].map(hash_id),
            "payee_vpa_hash": raw["nameDest"].map(hash_id),
            "label": is_fraud.map({True: "FRAUD", False: "LEGIT"}),
            "attack_class": is_fraud.map({True: "UNKNOWN", False: "NONE"}),
        }
        return self._assemble(mapping, n)

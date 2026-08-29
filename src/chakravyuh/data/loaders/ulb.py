"""Kaggle ULB credit-card fraud — real, but PCA-anonymised (V1..V28 carry no semantics).

Only ``Time``, ``Amount`` and ``Class`` map to the canonical schema; everything else
is unknowable at this layer and left NA.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from chakravyuh.data.loaders.base import SourceLoader

_REFERENCE = pd.Timestamp("2013-09-01")

__all__ = ["UlbLoader"]


class UlbLoader(SourceLoader):
    key = "ulb"

    def load_raw(self, path: Path) -> pd.DataFrame:
        path = Path(path)
        return pd.read_csv(path / "creditcard.csv" if path.is_dir() else path)

    def to_canonical(self, raw: pd.DataFrame) -> pd.DataFrame:
        raw = raw.reset_index(drop=True)
        raw = raw.loc[raw["Amount"] > 0].reset_index(drop=True)  # ULB contains zero-amount rows
        n = len(raw)
        is_fraud = raw["Class"].astype(int) == 1

        mapping: dict[str, Any] = {
            "txn_id": pd.Series([f"ulb_{i}" for i in range(n)]),
            "timestamp": _REFERENCE + pd.to_timedelta(raw["Time"].astype(float), unit="s"),
            "rail": "CARD",
            "channel": "CNP",
            "amount": raw["Amount"].astype(float),
            "label": is_fraud.map({True: "FRAUD", False: "LEGIT"}),
            "attack_class": is_fraud.map({True: "UNKNOWN", False: "NONE"}),
        }
        return self._assemble(mapping, n)

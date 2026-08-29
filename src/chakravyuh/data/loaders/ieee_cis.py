"""IEEE-CIS (Vesta) — real card-not-present transactions. The richest real source."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from chakravyuh.data.loaders.base import SourceLoader, hash_id

# TransactionDT is seconds from a fixed (undocumented) reference; this is the
# value the Kaggle community settled on. Only relative order matters downstream.
_REFERENCE = pd.Timestamp("2017-11-30")

__all__ = ["IeeeCisLoader"]


def _normalise_os(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).lower()
    if "windows" in text:
        return "windows"
    if "ios" in text or "iphone" in text:
        return "ios"
    if "mac" in text:
        return "macos"
    if any(token in text for token in ("android", "sm-", "samsung", "pixel", "huawei", "moto")):
        return "android"
    return "other"


class IeeeCisLoader(SourceLoader):
    key = "ieee_cis"

    def load_raw(self, path: Path) -> pd.DataFrame:
        path = Path(path)
        if path.is_dir():
            txn = pd.read_csv(path / "train_transaction.csv")
            identity = path / "train_identity.csv"
            if identity.exists():
                txn = txn.merge(pd.read_csv(identity), on="TransactionID", how="left")
            return txn
        return pd.read_csv(path)

    def to_canonical(self, raw: pd.DataFrame) -> pd.DataFrame:
        raw = raw.reset_index(drop=True)
        n = len(raw)
        is_fraud = raw["isFraud"].astype(int) == 1
        device_info = raw["DeviceInfo"] if "DeviceInfo" in raw.columns else pd.Series([None] * n)

        mapping: dict[str, Any] = {
            "txn_id": "ieee_" + raw["TransactionID"].astype(str),
            "timestamp": _REFERENCE
            + pd.to_timedelta(raw["TransactionDT"].astype("int64"), unit="s"),
            "rail": "CARD",
            "channel": "CNP",
            "amount": raw["TransactionAmt"].astype(float),
            "payer_device_id": device_info.map(hash_id),
            "device_os": device_info.map(_normalise_os),
            "label": is_fraud.map({True: "FRAUD", False: "LEGIT"}),
            "attack_class": is_fraud.map({True: "UNKNOWN", False: "NONE"}),
        }
        if "card1" in raw.columns:  # card identifier -> payer identity token
            mapping["payer_vpa_hash"] = raw["card1"].map(lambda v: hash_id(f"card:{v}"))
        return self._assemble(mapping, n)

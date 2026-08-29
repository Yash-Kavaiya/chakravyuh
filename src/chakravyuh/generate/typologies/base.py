"""The typology contract and the generic signature-driven injector."""

from __future__ import annotations

from typing import Protocol

import numpy as np
import pandas as pd

from chakravyuh.generate.spec import attack_class_of
from chakravyuh.schema.artifacts import SimSpec
from chakravyuh.schema.enums import AuthType, Label
from chakravyuh.schema.genome import AttackVector, SignatureShift

__all__ = ["GenericSignatureInjector", "Typology", "apply_shift", "relabel_as_fraud"]

_COUNT_FIELDS = frozenset(
    {
        "txn_velocity_1h",
        "txn_velocity_24h",
        "payer_dormancy_days",
        "beneficiary_fanin_24h",
        "hop_index",
        "payee_account_age_days",
    }
)
_BOOL_FIELDS = frozenset({"is_new_payee", "threeds_flag"})
_FRESH_ID_FIELDS = frozenset({"payer_device_id", "payee_vpa_hash", "payer_vpa_hash", "ip_hash"})
_FREE_TEXT_FIELDS = frozenset({"device_os", "mcc", "payer_bank", "payee_bank"})
_TRUE_TOKENS = frozenset({"true", "1", "yes", "y"})
_AUTH_VALUES = frozenset(a.value for a in AuthType)


class Typology(Protocol):
    """Turns a legit baseline into labelled fraud rows for one attack vector."""

    def inject(
        self,
        legit: pd.DataFrame,
        spec: SimSpec,
        vector: AttackVector,
        *,
        n: int,
        rng: np.random.Generator,
    ) -> pd.DataFrame: ...


def apply_shift(df: pd.DataFrame, shift: SignatureShift, rng: np.random.Generator) -> None:
    """Mutate ``df[shift.field]`` in place to realise one signature shift."""

    mag = shift.magnitude
    if shift.direction in ("increase", "decrease") and isinstance(mag, (int, float)):
        _apply_numeric(df, shift.field, shift.direction, float(mag))
    elif shift.direction == "categorical":
        _apply_categorical(df, shift.field, str(mag))
    else:
        _apply_structural(df, shift.field, str(mag), rng)


def _apply_numeric(df: pd.DataFrame, field: str, direction: str, m: float) -> None:
    if field == "amount":
        df[field] = (df[field].astype(float) * m).clip(lower=0.01).round(2)
    elif field == "session_behavior_score":
        df[field] = (df[field].astype(float).fillna(0.15) * m).clip(0.0, 0.999).round(4)
    elif field in _COUNT_FIELDS:
        base = df[field].fillna(0).astype(float)
        shifted = base + np.ceil(m) if direction == "increase" else (base * m).round()
        df[field] = shifted.clip(lower=0).astype("int64")


def _apply_categorical(df: pd.DataFrame, field: str, mag: str) -> None:
    if field in _BOOL_FIELDS:
        df[field] = mag.strip().lower() in _TRUE_TOKENS
    elif field == "auth_type" and mag.upper() in _AUTH_VALUES:
        df[field] = mag.upper()
    elif field in _FREE_TEXT_FIELDS:
        df[field] = mag


def _apply_structural(df: pd.DataFrame, field: str, mag: str, rng: np.random.Generator) -> None:
    n = len(df)
    if field in _FRESH_ID_FIELDS:
        df[field] = [f"{field}_{t:08x}" for t in rng.integers(0, 2**31, n)]
    elif field == "mandate_id":
        df[field] = [f"mnd_{i:07d}" for i in range(n)]
    elif field in ("geo_lat", "geo_long"):
        limit = 89.0 if field == "geo_lat" else 179.0
        df[field] = df[field].fillna(0.0).astype(float).add(37.0).clip(-limit, limit)
    elif field in _FREE_TEXT_FIELDS:
        df[field] = mag


def relabel_as_fraud(df: pd.DataFrame, vector: AttackVector) -> pd.DataFrame:
    """Stamp label / attack_class / fresh txn ids on a fraud frame."""

    out = df.reset_index(drop=True).copy()
    out["label"] = Label.FRAUD.value
    out["attack_class"] = attack_class_of(vector).value
    out["txn_id"] = [f"{vector.vector_id}-F-{i:07d}" for i in range(len(out))]
    return out


class GenericSignatureInjector:
    """Sample legit rows and apply every declared :class:`SignatureShift`."""

    def inject(
        self,
        legit: pd.DataFrame,
        spec: SimSpec,
        vector: AttackVector,
        *,
        n: int,
        rng: np.random.Generator,
    ) -> pd.DataFrame:
        sample = legit.sample(n=n, replace=n > len(legit), random_state=rng)
        fraud = relabel_as_fraud(sample, vector)
        for shift in vector.signature.values():
            apply_shift(fraud, shift, rng)
        return fraud

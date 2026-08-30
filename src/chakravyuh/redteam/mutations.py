"""Schema-bounded perturbation operators.

Each operator nudges the *fraud* rows toward the legitimate distribution on a few
declared columns and nothing else, so a mutated batch is still schema-valid. The
evasion engine chains them to see what slips past the current detector.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

__all__ = ["OPERATORS", "MutationOp", "apply_sequence"]

_CHANNELS_BY_RAIL: dict[str, tuple[str, ...]] = {
    "UPI": ("COLLECT", "INTENT", "QR", "MANDATE"),
    "IMPS": ("INTENT",),
    "NEFT": ("INTENT",),
    "RTGS": ("INTENT",),
    "CARD": ("CNP", "POS"),
    "AEPS": ("POS",),
}


@dataclass(frozen=True)
class MutationOp:
    name: str
    fields: tuple[str, ...]
    _fn: Callable[[pd.DataFrame, np.random.Generator], None]

    def apply(self, df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
        out = df.copy()
        self._fn(out, rng)
        return out


def _shrink_amount(df: pd.DataFrame, rng: np.random.Generator) -> None:
    factor = rng.uniform(0.25, 0.6, len(df))
    df["amount"] = (df["amount"].astype(float) * factor).clip(lower=0.01).round(2)


def _age_payee(df: pd.DataFrame, rng: np.random.Generator) -> None:
    bump = rng.integers(200, 900, len(df))
    df["payee_account_age_days"] = (
        df["payee_account_age_days"].fillna(0).astype("int64") + bump
    ).astype("int64")


def _cool_velocity(df: pd.DataFrame, rng: np.random.Generator) -> None:
    for col in ("txn_velocity_1h", "txn_velocity_24h"):
        factor = rng.uniform(0.2, 0.5, len(df))
        df[col] = (df[col].fillna(0).astype(float) * factor).round().clip(lower=0).astype("int64")


def _thin_fanin(df: pd.DataFrame, rng: np.random.Generator) -> None:
    factor = rng.uniform(0.1, 0.4, len(df))
    df["beneficiary_fanin_24h"] = (
        (df["beneficiary_fanin_24h"].fillna(0).astype(float) * factor).round().clip(lower=0)
    ).astype("int64")


def _shorten_chain(df: pd.DataFrame, rng: np.random.Generator) -> None:
    cut = rng.integers(1, 3, len(df))
    df["hop_index"] = (
        (df["hop_index"].fillna(0).astype("int64") - cut).clip(lower=0).astype("int64")
    )


def _switch_channel(df: pd.DataFrame, rng: np.random.Generator) -> None:
    new = df["channel"].astype(str).to_numpy().copy()
    for i, rail in enumerate(df["rail"].astype(str)):
        options = [c for c in _CHANNELS_BY_RAIL.get(rail, ()) if c != new[i]]
        if options:
            new[i] = options[int(rng.integers(0, len(options)))]
    df["channel"] = new


def _restore_device(df: pd.DataFrame, rng: np.random.Generator) -> None:
    ids = rng.integers(0, 2**31, len(df))
    df["payer_device_id"] = [f"dev_seen_{i:08x}" for i in ids]
    df["is_new_payee"] = False


OPERATORS: dict[str, MutationOp] = {
    op.name: op
    for op in (
        MutationOp("shrink_amount", ("amount",), _shrink_amount),
        MutationOp("age_payee", ("payee_account_age_days",), _age_payee),
        MutationOp("cool_velocity", ("txn_velocity_1h", "txn_velocity_24h"), _cool_velocity),
        MutationOp("thin_fanin", ("beneficiary_fanin_24h",), _thin_fanin),
        MutationOp("shorten_chain", ("hop_index",), _shorten_chain),
        MutationOp("switch_channel", ("channel",), _switch_channel),
        MutationOp("restore_device", ("payer_device_id", "is_new_payee"), _restore_device),
    )
}


def apply_sequence(
    df: pd.DataFrame, names: list[str], rng: np.random.Generator
) -> tuple[pd.DataFrame, list[str]]:
    """Apply the named operators in order; return the mutated frame and the names."""

    out = df
    for name in names:
        out = OPERATORS[name].apply(out, rng)
    return out, list(names)

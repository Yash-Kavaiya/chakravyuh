"""SDV tabular synthesis of the *legit* baseline.

GaussianCopula is the default (fast, CPU); TVAE and CTGAN sit behind the same
interface for ``--generator`` but never run on the fast test path. Output is
coerced back onto the canonical schema and always labelled LEGIT — fraud is the
typology injectors' job.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from chakravyuh.schema.enums import AttackClass, Label
from chakravyuh.schema.records import CANONICAL_COLUMNS

if TYPE_CHECKING:
    from typing import Self

__all__ = ["GENERATORS", "TabularSynthesizer"]

GENERATORS = ("gaussiancopula", "tvae", "ctgan")

_MODEL_COLUMNS = [c for c in CANONICAL_COLUMNS if c not in ("txn_id", "label", "attack_class")]
_COUNT_COLUMNS = (
    "payee_account_age_days",
    "txn_velocity_1h",
    "txn_velocity_24h",
    "payer_dormancy_days",
    "beneficiary_fanin_24h",
    "hop_index",
)
_WINDOW_DAYS = 90


def _make_synthesizer(generator: str, metadata: Any) -> Any:
    from sdv.single_table import (
        CTGANSynthesizer,
        GaussianCopulaSynthesizer,
        TVAESynthesizer,
    )

    return {
        "gaussiancopula": GaussianCopulaSynthesizer,
        "tvae": TVAESynthesizer,
        "ctgan": CTGANSynthesizer,
    }[generator](metadata)


class TabularSynthesizer:
    def __init__(self, generator: str = "gaussiancopula") -> None:
        if generator not in GENERATORS:
            raise ValueError(f"unknown generator {generator!r}; choose from {GENERATORS}")
        self.generator = generator
        self._synth: Any | None = None

    def fit(self, real: pd.DataFrame) -> Self:
        import warnings

        from sdv.metadata import Metadata

        frame = real.loc[:, [c for c in _MODEL_COLUMNS if c in real.columns]].copy()
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=".*save_to_json.*", category=UserWarning)
            metadata = Metadata.detect_from_dataframe(frame)
            self._synth = _make_synthesizer(self.generator, metadata)
            self._synth.fit(frame)
        return self

    def sample(self, n: int, *, seed: int | None = None) -> pd.DataFrame:
        if self._synth is None:
            raise RuntimeError("TabularSynthesizer.sample called before fit")
        if seed is not None:
            np.random.seed(seed)
        raw = self._synth.sample(num_rows=n)
        return _coerce_legit(raw, n)


def _coerce_legit(raw: pd.DataFrame, n: int) -> pd.DataFrame:
    df = raw.reset_index(drop=True).copy()
    for col in _MODEL_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    df["amount"] = (
        pd.to_numeric(df["amount"], errors="coerce").fillna(1.0).clip(lower=0.01).round(2)
    )
    df["geo_lat"] = pd.to_numeric(df["geo_lat"], errors="coerce").clip(-90.0, 90.0)
    df["geo_long"] = pd.to_numeric(df["geo_long"], errors="coerce").clip(-180.0, 180.0)
    df["session_behavior_score"] = pd.to_numeric(
        df["session_behavior_score"], errors="coerce"
    ).clip(0.0, 1.0)
    for col in _COUNT_COLUMNS:
        df[col] = (
            pd.to_numeric(df[col], errors="coerce").fillna(0).round().clip(lower=0).astype("int64")
        )

    as_of = pd.Timestamp.now().normalize()  # floored to the day for reproducibility
    floor = as_of - pd.Timedelta(days=_WINDOW_DAYS)
    ts = pd.to_datetime(df["timestamp"], errors="coerce").fillna(as_of)
    ts = ts.where(ts <= as_of, as_of)
    df["timestamp"] = ts.where(ts >= floor, floor)

    df = df.head(n).reset_index(drop=True)
    df["txn_id"] = [f"synth-{i:07d}" for i in range(len(df))]
    df["label"] = Label.LEGIT.value
    df["attack_class"] = AttackClass.NONE.value
    return df.loc[:, CANONICAL_COLUMNS]

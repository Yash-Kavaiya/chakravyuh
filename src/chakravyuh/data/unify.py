"""Merge per-source canonical frames into one time-sorted unified dataset.

The unify step is the last line of defence against label leakage: no column whose
name looks derived from the target ever reaches ``data/interim/unified.parquet``.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

import pandas as pd

from chakravyuh.schema.records import validate_records

__all__ = ["LEAKY_PATTERNS", "LeakageError", "assert_no_leakage", "unify"]

LEAKY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"balance", re.IGNORECASE),
    re.compile(r"^is_?fraud", re.IGNORECASE),
    re.compile(r"^is_?flagged", re.IGNORECASE),
    re.compile(r"^class$", re.IGNORECASE),
)


class LeakageError(ValueError):
    """Raised when a frame carries a column that would leak the label."""


def assert_no_leakage(df: pd.DataFrame) -> None:
    offenders = sorted(
        str(col) for col in df.columns if any(p.search(str(col)) for p in LEAKY_PATTERNS)
    )
    if offenders:
        raise LeakageError(f"columns look label-derived and must be dropped: {offenders}")


def unify(frames: Sequence[pd.DataFrame], *, allow_unlabeled: bool = False) -> pd.DataFrame:
    """Concatenate, de-duplicate on ``txn_id``, validate, and sort by ``timestamp``."""

    if len(frames) == 0:
        raise ValueError("unify: no frames to combine")

    combined = pd.concat(list(frames), ignore_index=True)
    assert_no_leakage(combined)

    combined = combined.drop_duplicates(subset="txn_id", keep="first").reset_index(drop=True)
    validated = validate_records(combined, allow_unlabeled=allow_unlabeled)
    return validated.sort_values("timestamp", kind="stable").reset_index(drop=True)

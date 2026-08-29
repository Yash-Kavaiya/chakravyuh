"""Shared machinery for per-source loaders.

A loader has two jobs: read a source's raw files, and map its columns onto the
canonical schema. Everything a source cannot provide is left NA; nothing that
could leak the label is ever mapped.
"""

from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import pandas as pd

from chakravyuh.schema.records import CANONICAL_COLUMNS

__all__ = ["PROVENANCE_COLUMN", "SourceLoader", "blank_canonical_frame", "hash_id"]

PROVENANCE_COLUMN = "source"


def blank_canonical_frame(n: int) -> pd.DataFrame:
    """An ``n``-row frame with every canonical column present and all-NA.

    Uses ``None`` (not ``pd.NA``) so downstream coercion to numpy float dtypes works.
    """

    return pd.DataFrame({col: pd.Series([None] * n, dtype="object") for col in CANONICAL_COLUMNS})


def hash_id(value: Any, *, length: int = 12) -> str | None:
    """Stable short hex digest of an identifier; ``None`` passes through as ``None``."""

    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return hashlib.sha1(str(value).encode(), usedforsecurity=False).hexdigest()[:length]


class SourceLoader(ABC):
    """Base class for dataset loaders."""

    #: registry key, matches ``configs/datasets.yaml`` and ``PROVENANCE_COLUMN`` values
    key: str

    @abstractmethod
    def load_raw(self, path: Path) -> pd.DataFrame:
        """Read the source's raw file(s) from ``path`` (a file or a directory)."""

    @abstractmethod
    def to_canonical(self, raw: pd.DataFrame) -> pd.DataFrame:
        """Map ``raw`` onto exactly ``CANONICAL_COLUMNS`` + the provenance column."""

    def load_canonical(self, path: Path) -> pd.DataFrame:
        return self.to_canonical(self.load_raw(path))

    def _assemble(self, mapping: dict[str, Any], n: int) -> pd.DataFrame:
        """Build the canonical frame from a ``column -> Series/scalar`` mapping."""

        frame = blank_canonical_frame(n)
        for column, value in mapping.items():
            if column not in CANONICAL_COLUMNS:
                raise KeyError(f"{column!r} is not a canonical column")
            frame[column] = value if pd.api.types.is_list_like(value) else [value] * n
        frame[PROVENANCE_COLUMN] = self.key
        return frame

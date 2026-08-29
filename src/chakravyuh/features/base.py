"""The feature-transformer contract.

Every transformer is **past-only**: a row's features depend only on rows that
occurred strictly before it. Fitted state is derived from training rows alone.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

__all__ = ["FeatureTransformer"]


class FeatureTransformer(ABC):
    """Fills a set of derived columns on a canonical frame, without peeking ahead."""

    #: short identifier
    name: str
    #: canonical column names this transformer populates
    produces: tuple[str, ...]

    @abstractmethod
    def fit(self, train: pd.DataFrame) -> FeatureTransformer:
        """Learn any state from training rows only. Returns ``self``."""

    @abstractmethod
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return a copy of ``df`` with ``self.produces`` populated.

        Rows are treated as history for one another in timestamp order; nothing
        at or after a row's timestamp influences that row.
        """

    def fit_transform(self, train: pd.DataFrame) -> pd.DataFrame:
        return self.fit(train).transform(train)

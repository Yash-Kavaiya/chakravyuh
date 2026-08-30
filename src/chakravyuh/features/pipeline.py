"""Compose feature transformers and encode the result into a numeric design matrix.

Categorical vocabularies and the final column list are learned on training rows
only; ``transform`` reindexes to that exact column set so train and score always
agree, and an unseen category simply lands as all-zeros.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.features.base import FeatureTransformer
from chakravyuh.features.history import HistoricalFeatures
from chakravyuh.schema.artifacts import FeatureSpec

__all__ = ["FeaturePipeline", "default_pipeline"]

_CATEGORICAL = ("rail", "channel", "auth_type", "device_os")
_NUMERIC = (
    "geo_lat",
    "geo_long",
    "payee_account_age_days",
    "session_behavior_score",
    "txn_velocity_1h",
    "txn_velocity_24h",
    "payer_dormancy_days",
    "beneficiary_fanin_24h",
    "hop_index",
)
_BOOLEAN = ("is_new_payee", "threeds_flag")


class FeaturePipeline:
    def __init__(
        self, *, name: str = "baseline", transformers: list[FeatureTransformer] | None = None
    ) -> None:
        self.name = name
        self.transformers: list[FeatureTransformer] = (
            transformers if transformers is not None else [HistoricalFeatures()]
        )
        self._categories: dict[str, list[str]] = {}
        self._columns: list[str] = []
        self._fitted = False

    def fit(self, train: pd.DataFrame) -> FeaturePipeline:
        enriched = self._enrich(train, fit=True)
        for column in _CATEGORICAL:
            values = enriched[column].astype("string").dropna().unique()
            self._categories[column] = sorted(str(v) for v in values)
        self._columns = list(self._encode(enriched).columns)
        self._fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if not self._fitted:
            raise RuntimeError("FeaturePipeline.transform called before fit")
        encoded = self._encode(self._enrich(df, fit=False))
        return encoded.reindex(columns=self._columns, fill_value=0.0)

    def transform_serving(self, df: pd.DataFrame) -> pd.DataFrame:
        """Encode a frame that already carries its derived columns — the /score path.

        Skips the history transformers entirely: the scorer never recomputes
        velocity, it trusts what the caller passed in.
        """

        if not self._fitted:
            raise RuntimeError("FeaturePipeline.transform_serving called before fit")
        return self._encode(df).reindex(columns=self._columns, fill_value=0.0)

    def fit_transform(self, train: pd.DataFrame) -> tuple[pd.DataFrame, FeatureSpec]:
        self.fit(train)
        return self.transform(train), self.feature_spec

    @property
    def feature_spec(self) -> FeatureSpec:
        return FeatureSpec(
            name=self.name,
            columns=list(self._columns),
            version="1",
            params={
                "categories": self._categories,
                "transformers": [t.name for t in self.transformers],
            },
        )

    # -- internals ---------------------------------------------------------------

    def _enrich(self, df: pd.DataFrame, *, fit: bool) -> pd.DataFrame:
        out = df
        for transformer in self.transformers:
            if fit:
                transformer.fit(df)
            out = transformer.transform(out)
        return out

    def _encode(self, enriched: pd.DataFrame) -> pd.DataFrame:
        ts = pd.to_datetime(enriched["timestamp"])
        amount = pd.to_numeric(enriched["amount"], errors="coerce")

        out = pd.DataFrame(index=enriched.index)
        out["amount"] = amount.astype("float64")
        out["amount_log1p"] = np.log1p(amount.clip(lower=0.0)).astype("float64")
        out["hour"] = ts.dt.hour.astype("float64")
        out["dow"] = ts.dt.dayofweek.astype("float64")

        for column in _NUMERIC:
            out[column] = pd.to_numeric(enriched[column], errors="coerce").astype("float64")
        for column in _BOOLEAN:
            out[column] = enriched[column].map({True: 1.0, False: 0.0}).astype("float64")
        out["has_device_id"] = enriched["payer_device_id"].notna().astype("float64")
        out["has_geo"] = enriched["geo_lat"].notna().astype("float64")

        for column in _CATEGORICAL:
            values = enriched[column].astype("string")
            for category in self._categories.get(column, []):
                out[f"{column}={category}"] = (values == category).astype("float64")
        return out


def default_pipeline() -> FeaturePipeline:
    return FeaturePipeline(name="baseline", transformers=[HistoricalFeatures()])

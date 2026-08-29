"""Tests for the feature pipeline: enriched canonical frame -> numeric design matrix."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from chakravyuh.features.pipeline import FeaturePipeline, default_pipeline
from chakravyuh.schema.artifacts import FeatureSpec
from chakravyuh.schema.enums import Channel, Rail
from tests.fixtures.factories import make_txn_frame


def _training_frame(n: int = 60) -> pd.DataFrame:
    df = make_txn_frame(n)
    df["timestamp"] = pd.date_range("2026-01-01", periods=n, freq="17min")
    df["payer_vpa_hash"] = [f"P{i % 8}" for i in range(n)]
    df["payee_vpa_hash"] = [f"Q{i % 11}" for i in range(n)]
    df["rail"] = [Rail.UPI if i % 2 else Rail.CARD for i in range(n)]
    df["channel"] = [Channel.INTENT if i % 3 else Channel.CNP for i in range(n)]
    df["amount"] = np.linspace(50, 9000, n)
    return df


class TestFitTransform:
    def test_returns_a_numeric_matrix_and_a_feature_spec(self) -> None:
        pipe = default_pipeline()
        X, spec = pipe.fit_transform(_training_frame())

        assert isinstance(spec, FeatureSpec)
        assert list(X.columns) == spec.columns
        assert len(spec.columns) > 0
        assert all(np.issubdtype(dt, np.number) for dt in X.dtypes)

    def test_drops_identifiers_label_and_timestamp(self) -> None:
        X, _ = default_pipeline().fit_transform(_training_frame())
        for banned in ("txn_id", "timestamp", "label", "attack_class", "payer_vpa_hash", "source"):
            assert banned not in X.columns

    def test_one_hot_encodes_known_categories(self) -> None:
        X, _ = default_pipeline().fit_transform(_training_frame())
        assert "rail=UPI" in X.columns
        assert "rail=CARD" in X.columns
        assert set(X["rail=UPI"].unique()) <= {0.0, 1.0}

    def test_derived_history_columns_are_present(self) -> None:
        X, _ = default_pipeline().fit_transform(_training_frame())
        for col in ("txn_velocity_1h", "txn_velocity_24h", "beneficiary_fanin_24h"):
            assert col in X.columns


class TestTransformConsistency:
    def test_transform_matches_fitted_columns_exactly(self) -> None:
        pipe = default_pipeline()
        train = _training_frame(60)
        pipe.fit(train)
        test = _training_frame(20)
        test["timestamp"] = pd.date_range("2026-02-01", periods=20, freq="17min")
        Xt = pipe.transform(test)
        assert list(Xt.columns) == pipe.feature_spec.columns

    def test_unseen_category_produces_no_new_column(self) -> None:
        pipe = default_pipeline()
        pipe.fit(_training_frame(40))
        exotic = _training_frame(5)
        exotic["rail"] = Rail.RTGS  # absent from training
        Xt = pipe.transform(exotic)
        assert list(Xt.columns) == pipe.feature_spec.columns
        assert (Xt.filter(like="rail=").sum(axis=1) == 0).all()

    def test_is_deterministic(self) -> None:
        train = _training_frame(50)
        a, _ = default_pipeline().fit_transform(train)
        b, _ = default_pipeline().fit_transform(train)
        pd.testing.assert_frame_equal(a, b)

    def test_permuting_the_label_does_not_change_the_matrix(self) -> None:
        train = _training_frame(50)
        base, _ = default_pipeline().fit_transform(train)
        shuffled = train.copy()
        shuffled["label"] = shuffled["label"].sample(frac=1.0, random_state=1).to_numpy()
        after, _ = default_pipeline().fit_transform(shuffled)
        pd.testing.assert_frame_equal(base, after)


def test_pipeline_requires_fit_before_transform() -> None:
    with pytest.raises(RuntimeError, match="fit"):
        FeaturePipeline().transform(_training_frame(3))

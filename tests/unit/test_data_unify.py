"""Tests for unify(): concatenate per-source canonical frames, guard against leakage."""

from __future__ import annotations

import pandas as pd
import pytest

from chakravyuh.data.loaders import IeeeCisLoader, PaysimLoader, UlbLoader
from chakravyuh.data.loaders.base import PROVENANCE_COLUMN
from chakravyuh.data.unify import LeakageError, assert_no_leakage, unify
from chakravyuh.schema.records import CANONICAL_COLUMNS, validate_records
from tests.fixtures.raw_samples import ieee_cis_raw, paysim_raw, ulb_raw


@pytest.fixture
def canonical_frames() -> list[pd.DataFrame]:
    return [
        IeeeCisLoader().to_canonical(ieee_cis_raw(50)),
        UlbLoader().to_canonical(ulb_raw(50)),
        PaysimLoader().to_canonical(paysim_raw(50)),
    ]


class TestUnify:
    def test_concatenates_and_time_sorts(self, canonical_frames: list[pd.DataFrame]) -> None:
        out = unify(canonical_frames)
        assert out["timestamp"].is_monotonic_increasing
        assert set(out[PROVENANCE_COLUMN].unique()) == {"ieee_cis", "ulb", "paysim"}
        assert list(out.columns[: len(CANONICAL_COLUMNS)]) == CANONICAL_COLUMNS

    def test_deduplicates_on_txn_id(self, canonical_frames: list[pd.DataFrame]) -> None:
        doubled = [*canonical_frames, canonical_frames[0]]
        out = unify(doubled)
        assert out["txn_id"].is_unique

    def test_rejects_an_empty_frame_list(self) -> None:
        with pytest.raises(ValueError, match="no frames"):
            unify([])

    def test_output_validates_against_the_canonical_schema(
        self, canonical_frames: list[pd.DataFrame]
    ) -> None:
        validate_records(unify(canonical_frames))  # must not raise


class TestLeakageGuard:
    def test_flags_balance_columns(self) -> None:
        df = pd.DataFrame({"txn_id": ["a"], "oldbalanceOrg": [10.0], "newbalanceDest": [5.0]})
        with pytest.raises(LeakageError, match="balance"):
            assert_no_leakage(df)

    def test_flags_raw_fraud_indicator_columns(self) -> None:
        with pytest.raises(LeakageError):
            assert_no_leakage(pd.DataFrame({"txn_id": ["a"], "isFraud": [1]}))
        with pytest.raises(LeakageError):
            assert_no_leakage(pd.DataFrame({"txn_id": ["a"], "Class": [0]}))

    def test_passes_a_clean_canonical_frame(self, canonical_frames: list[pd.DataFrame]) -> None:
        assert_no_leakage(canonical_frames[2])  # paysim — balances were dropped by the loader

    def test_unify_raises_if_a_leaky_column_sneaks_in(
        self, canonical_frames: list[pd.DataFrame]
    ) -> None:
        tainted = canonical_frames[0].copy()
        tainted["newbalanceOrig"] = 0.0
        with pytest.raises(LeakageError):
            unify([tainted])

    def test_attack_class_is_not_treated_as_leakage(
        self, canonical_frames: list[pd.DataFrame]
    ) -> None:
        assert_no_leakage(canonical_frames[0])  # has an 'attack_class' column

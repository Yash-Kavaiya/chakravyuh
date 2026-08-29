"""Tests for the canonical transaction schema — the contract every producer honours."""

from __future__ import annotations

import pandas as pd
import pytest

from chakravyuh.schema import records
from chakravyuh.schema.enums import AttackClass, Label, Rail
from chakravyuh.schema.records import (
    CANONICAL_COLUMNS,
    SCHEMA_VERSION,
    TxnRecord,
    validate_records,
)
from tests.fixtures.factories import make_txn_frame, make_txn_row


class TestCanonicalColumns:
    def test_there_are_exactly_28_columns_in_documented_order(self) -> None:
        assert len(CANONICAL_COLUMNS) == 28
        assert CANONICAL_COLUMNS[0] == "txn_id"
        assert CANONICAL_COLUMNS[-2:] == ["label", "attack_class"]

    def test_schema_version_is_semver(self) -> None:
        parts = SCHEMA_VERSION.split(".")
        assert len(parts) == 3
        assert all(p.isdigit() for p in parts)


class TestTxnRecordModel:
    def test_accepts_a_well_formed_row(self) -> None:
        rec = TxnRecord.model_validate(make_txn_row())
        assert rec.rail is Rail.UPI
        assert rec.amount == 1250.0

    def test_round_trips_through_json(self) -> None:
        rec = TxnRecord.model_validate(make_txn_row())
        assert TxnRecord.model_validate_json(rec.model_dump_json()) == rec

    def test_rejects_non_positive_amount(self) -> None:
        with pytest.raises(ValueError, match="amount"):
            TxnRecord.model_validate(make_txn_row(amount=0.0))

    def test_rejects_unknown_rail(self) -> None:
        with pytest.raises(ValueError):
            TxnRecord.model_validate(make_txn_row(rail="SWIFT"))

    def test_rejects_latitude_out_of_range(self) -> None:
        with pytest.raises(ValueError):
            TxnRecord.model_validate(make_txn_row(geo_lat=101.0))

    def test_rejects_session_behavior_score_above_one(self) -> None:
        with pytest.raises(ValueError):
            TxnRecord.model_validate(make_txn_row(session_behavior_score=1.5))

    def test_allows_nullable_context_fields_to_be_none(self) -> None:
        rec = TxnRecord.model_validate(
            make_txn_row(mcc=None, payer_device_id=None, geo_lat=None, geo_long=None)
        )
        assert rec.mcc is None
        assert rec.geo_lat is None

    def test_rejects_negative_velocity(self) -> None:
        with pytest.raises(ValueError):
            TxnRecord.model_validate(make_txn_row(txn_velocity_24h=-1))


class TestValidateRecordsFrame:
    def test_valid_frame_passes_and_is_returned(self) -> None:
        df = make_txn_frame(6)
        out = validate_records(df)
        assert list(out.columns[: len(CANONICAL_COLUMNS)]) == CANONICAL_COLUMNS
        assert len(out) == 6

    def test_rejects_frame_missing_a_required_column(self) -> None:
        df = make_txn_frame(4).drop(columns=["auth_type"])
        with pytest.raises(records.SchemaError):
            validate_records(df)

    def test_rejects_bad_enum_value_in_a_column(self) -> None:
        df = make_txn_frame(4)
        df.loc[2, "channel"] = "TELEPATHY"
        with pytest.raises(records.SchemaError):
            validate_records(df)

    def test_rejects_negative_amount_in_a_row(self) -> None:
        df = make_txn_frame(4)
        df.loc[1, "amount"] = -5.0
        with pytest.raises(records.SchemaError):
            validate_records(df)

    def test_rejects_future_timestamp(self) -> None:
        df = make_txn_frame(3)
        df.loc[0, "timestamp"] = pd.Timestamp.now() + pd.Timedelta(days=2)
        with pytest.raises(records.SchemaError):
            validate_records(df)

    def test_labelled_frame_requires_label_by_default(self) -> None:
        df = make_txn_frame(3).drop(columns=["label", "attack_class"])
        with pytest.raises(records.SchemaError):
            validate_records(df)

    def test_allow_unlabeled_permits_missing_label_columns(self) -> None:
        df = make_txn_frame(3).drop(columns=["label", "attack_class"])
        out = validate_records(df, allow_unlabeled=True)
        assert len(out) == 3

    def test_fraud_rows_may_carry_a_real_attack_class(self) -> None:
        df = make_txn_frame(4, label=Label.FRAUD, attack_class=AttackClass.I1)
        out = validate_records(df)
        assert (out["attack_class"] == "I1").all()

    def test_derived_and_rail_specific_columns_may_be_entirely_na(self) -> None:
        # unified.parquet carries only the raw core; features are added in Phase 2.
        df = make_txn_frame(5)
        for col in (
            "payer_vpa_hash",
            "payee_bank",
            "auth_type",
            "threeds_flag",
            "is_new_payee",
            "txn_velocity_1h",
            "txn_velocity_24h",
            "payer_dormancy_days",
            "beneficiary_fanin_24h",
            "hop_index",
        ):
            df[col] = None
        out = validate_records(df)
        assert out["txn_velocity_1h"].isna().all()
        assert out["auth_type"].isna().all()

    def test_coerces_slightly_off_dtypes(self) -> None:
        df = make_txn_frame(3)
        df["amount"] = df["amount"].astype("object")
        df["threeds_flag"] = df["threeds_flag"].astype("object")
        out = validate_records(df)
        assert out["amount"].dtype.kind == "f"

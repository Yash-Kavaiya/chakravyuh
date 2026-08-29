"""Per-source loaders: raw columns -> canonical schema, no leakage, no invention."""

from __future__ import annotations

import pandas as pd
import pytest

from chakravyuh.data.loaders import IeeeCisLoader, PaysimLoader, UlbLoader
from chakravyuh.data.loaders.base import PROVENANCE_COLUMN, SourceLoader
from chakravyuh.schema.records import CANONICAL_COLUMNS, validate_records
from tests.fixtures.raw_samples import ieee_cis_raw, paysim_raw, ulb_raw

_CASES = [
    (IeeeCisLoader(), ieee_cis_raw(60), "ieee_cis"),
    (UlbLoader(), ulb_raw(60), "ulb"),
    (PaysimLoader(), paysim_raw(60), "paysim"),
]


@pytest.mark.parametrize(("loader", "raw", "key"), _CASES, ids=lambda v: getattr(v, "key", ""))
class TestLoaderContract:
    def test_output_is_exactly_canonical_columns_plus_source(
        self, loader: SourceLoader, raw: pd.DataFrame, key: str
    ) -> None:
        out = loader.to_canonical(raw)
        assert list(out.columns) == [*CANONICAL_COLUMNS, PROVENANCE_COLUMN]
        assert (out[PROVENANCE_COLUMN] == key).all()

    def test_output_passes_canonical_validation(
        self, loader: SourceLoader, raw: pd.DataFrame, key: str
    ) -> None:
        validate_records(loader.to_canonical(raw))

    def test_core_fields_are_always_populated(
        self, loader: SourceLoader, raw: pd.DataFrame, key: str
    ) -> None:
        out = loader.to_canonical(raw)
        for col in ("txn_id", "timestamp", "rail", "channel", "amount", "label"):
            assert out[col].notna().all(), col

    def test_amount_is_strictly_positive(
        self, loader: SourceLoader, raw: pd.DataFrame, key: str
    ) -> None:
        assert (loader.to_canonical(raw)["amount"] > 0).all()

    def test_no_balance_or_target_columns_survive(
        self, loader: SourceLoader, raw: pd.DataFrame, key: str
    ) -> None:
        cols = {c.lower() for c in loader.to_canonical(raw).columns}
        assert not any("balance" in c for c in cols)
        assert "isfraud" not in cols
        assert "class" not in cols


class TestIeeeCisMapping:
    def test_label_and_attack_class_reflect_isfraud(self) -> None:
        raw = ieee_cis_raw(40)
        out = IeeeCisLoader().to_canonical(raw)
        fraud = out["label"] == "FRAUD"
        assert (out.loc[fraud, "attack_class"] == "UNKNOWN").all()
        assert (out.loc[~fraud, "attack_class"] == "NONE").all()
        assert fraud.sum() == int(raw["isFraud"].sum())

    def test_timestamp_is_monotonic_with_transaction_dt(self) -> None:
        raw = ieee_cis_raw(30).sort_values("TransactionDT")
        out = IeeeCisLoader().to_canonical(raw)
        assert out["timestamp"].is_monotonic_increasing

    def test_rail_is_card_and_device_os_is_normalised(self) -> None:
        out = IeeeCisLoader().to_canonical(ieee_cis_raw(50))
        assert (out["rail"] == "CARD").all()
        assert set(out["device_os"].dropna().unique()) <= {
            "windows",
            "ios",
            "macos",
            "android",
            "other",
        }


class TestUlbMapping:
    def test_zero_amount_rows_are_dropped(self) -> None:
        raw = ulb_raw(80)
        assert (raw["Amount"] == 0).any()
        out = UlbLoader().to_canonical(raw)
        assert (out["amount"] > 0).all()
        assert len(out) == int((raw["Amount"] > 0).sum())


class TestPaysimMapping:
    def test_transfer_type_maps_to_a_transfer_rail(self) -> None:
        raw = paysim_raw(60)
        out = PaysimLoader().to_canonical(raw)
        transfers = out.loc[raw.reset_index(drop=True)["type"] == "TRANSFER", "rail"]
        assert set(transfers) <= {"IMPS", "UPI", "NEFT"}

    def test_party_names_become_opaque_hashes(self) -> None:
        raw = paysim_raw(40)
        out = PaysimLoader().to_canonical(raw)
        assert out["payer_vpa_hash"].notna().all()
        assert not out["payer_vpa_hash"].astype(str).str.startswith("C").any()

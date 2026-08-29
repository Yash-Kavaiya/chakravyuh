"""Unit tests for the individual signature-shift operators."""

from __future__ import annotations

import numpy as np
import pandas as pd

from chakravyuh.generate.typologies.base import apply_shift
from chakravyuh.schema.genome import SignatureShift
from tests.fixtures.factories import make_txn_frame


def _shift(field: str, direction: str, magnitude: float | str) -> SignatureShift:
    return SignatureShift.model_validate(
        {"field": field, "direction": direction, "magnitude": magnitude, "note": "x"}
    )


def _frame(n: int = 20) -> pd.DataFrame:
    return make_txn_frame(n)


def test_count_decrease_scales_down_and_stays_a_nonneg_int() -> None:
    df = _frame()
    df["txn_velocity_24h"] = 10
    apply_shift(df, _shift("txn_velocity_24h", "decrease", 0.2), np.random.default_rng(0))
    assert (df["txn_velocity_24h"] == 2).all()
    assert df["txn_velocity_24h"].dtype == "int64"


def test_categorical_auth_type_sets_a_valid_enum_value() -> None:
    df = _frame()
    apply_shift(df, _shift("auth_type", "categorical", "FRICTIONLESS"), np.random.default_rng(0))
    assert (df["auth_type"] == "FRICTIONLESS").all()


def test_categorical_free_text_sets_the_label() -> None:
    df = _frame()
    apply_shift(df, _shift("device_os", "categorical", "emulator"), np.random.default_rng(0))
    assert (df["device_os"] == "emulator").all()


def test_structural_fresh_id_makes_each_row_unique() -> None:
    df = _frame(30)
    apply_shift(df, _shift("payer_device_id", "structural", "new-device"), np.random.default_rng(1))
    assert df["payer_device_id"].is_unique


def test_structural_mandate_id_populates_the_column() -> None:
    df = _frame()
    df["mandate_id"] = None
    apply_shift(df, _shift("mandate_id", "structural", "new-cap"), np.random.default_rng(0))
    assert df["mandate_id"].notna().all()


def test_structural_geo_shift_stays_in_range() -> None:
    df = _frame()
    apply_shift(df, _shift("geo_lat", "structural", "out-of-state"), np.random.default_rng(0))
    assert df["geo_lat"].between(-90.0, 90.0).all()

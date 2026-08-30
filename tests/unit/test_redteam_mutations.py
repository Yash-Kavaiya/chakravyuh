"""Tests for the schema-bounded evasion mutation operators."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from chakravyuh.redteam.mutations import OPERATORS, apply_sequence
from chakravyuh.schema.records import CANONICAL_COLUMNS, validate_records
from tests.fixtures.factories import make_txn_frame


def _fraud(n: int = 40, *, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = make_txn_frame(n, label="FRAUD", attack_class="I3")
    df["amount"] = rng.uniform(500, 40_000, n).round(2)
    df["payee_account_age_days"] = rng.integers(1, 20, n)
    df["txn_velocity_1h"] = rng.integers(3, 12, n)
    df["txn_velocity_24h"] = df["txn_velocity_1h"] + rng.integers(5, 30, n)
    df["beneficiary_fanin_24h"] = rng.integers(6, 15, n)
    df["hop_index"] = rng.integers(2, 6, n)
    df["rail"] = "UPI"
    df["channel"] = "COLLECT"
    return df


@pytest.mark.parametrize("name", list(OPERATORS))
class TestOperatorContract:
    def test_output_stays_schema_valid(self, name: str) -> None:
        op = OPERATORS[name]
        out = op.apply(_fraud(), np.random.default_rng(1))
        validate_records(out)

    def test_touches_only_its_declared_fields(self, name: str) -> None:
        op = OPERATORS[name]
        df = _fraud(seed=2)
        out = op.apply(df, np.random.default_rng(2))
        untouched = [c for c in CANONICAL_COLUMNS if c not in op.fields]
        pd.testing.assert_frame_equal(out[untouched], df[untouched])

    def test_is_deterministic_for_a_generator(self, name: str) -> None:
        op = OPERATORS[name]
        df = _fraud(seed=3)
        a = op.apply(df, np.random.default_rng(5))
        b = op.apply(df, np.random.default_rng(5))
        pd.testing.assert_frame_equal(a, b)

    def test_actually_changes_the_target_fields(self, name: str) -> None:
        op = OPERATORS[name]
        df = _fraud(seed=4)
        out = op.apply(df, np.random.default_rng(7))
        assert any(not out[f].equals(df[f]) for f in op.fields)


class TestSpecificOperators:
    def test_shrink_amount_lowers_amounts(self) -> None:
        df = _fraud(seed=1)
        out = OPERATORS["shrink_amount"].apply(df, np.random.default_rng(1))
        assert out["amount"].mean() < df["amount"].mean()
        assert (out["amount"] > 0).all()

    def test_age_payee_raises_account_age(self) -> None:
        df = _fraud(seed=1)
        out = OPERATORS["age_payee"].apply(df, np.random.default_rng(1))
        assert (out["payee_account_age_days"] >= df["payee_account_age_days"]).all()

    def test_switch_channel_keeps_a_rail_valid_channel(self) -> None:
        df = _fraud(seed=1)
        out = OPERATORS["switch_channel"].apply(df, np.random.default_rng(1))
        validate_records(out)
        assert set(out["channel"]) <= {"COLLECT", "INTENT", "QR", "MANDATE"}


class TestApplySequence:
    def test_applies_named_operators_in_order_and_reports_them(self) -> None:
        df = _fraud(seed=1)
        out, applied = apply_sequence(
            df, ["shrink_amount", "cool_velocity"], np.random.default_rng(1)
        )
        assert applied == ["shrink_amount", "cool_velocity"]
        validate_records(out)
        assert out["amount"].mean() < df["amount"].mean()
        assert out["txn_velocity_24h"].mean() < df["txn_velocity_24h"].mean()

    def test_unknown_operator_name_raises(self) -> None:
        with pytest.raises(KeyError):
            apply_sequence(_fraud(), ["nope"], np.random.default_rng(1))

"""Tests for the past-only historical feature transformer."""

from __future__ import annotations

import pandas as pd
import pytest

from chakravyuh.features.history import HistoricalFeatures
from tests.fixtures.factories import make_txn_frame


def _frame(rows: list[dict[str, object]]) -> pd.DataFrame:
    base = make_txn_frame(len(rows)).reset_index(drop=True)
    for key in {k for row in rows for k in row}:
        column = base[key].tolist()
        for i, row in enumerate(rows):
            if key in row:
                column[i] = row[key]
        base[key] = column
    return base


@pytest.fixture
def payer_history() -> pd.DataFrame:
    ts = pd.Timestamp("2026-01-01 00:00:00")
    return _frame(
        [
            {"txn_id": "a", "timestamp": ts, "payer_vpa_hash": "P", "payee_vpa_hash": "X"},
            {
                "txn_id": "b",
                "timestamp": ts + pd.Timedelta(minutes=10),
                "payer_vpa_hash": "P",
                "payee_vpa_hash": "Y",
            },
            {
                "txn_id": "c",
                "timestamp": ts + pd.Timedelta(minutes=30),
                "payer_vpa_hash": "P",
                "payee_vpa_hash": "X",
            },
            {
                "txn_id": "d",
                "timestamp": ts + pd.Timedelta(hours=5),
                "payer_vpa_hash": "P",
                "payee_vpa_hash": "Z",
            },
            {
                "txn_id": "e",
                "timestamp": ts + pd.Timedelta(days=3),
                "payer_vpa_hash": "P",
                "payee_vpa_hash": "X",
            },
        ]
    )


class TestVelocity:
    def test_counts_only_prior_transactions_in_the_window(
        self, payer_history: pd.DataFrame
    ) -> None:
        out = HistoricalFeatures().fit_transform(payer_history).set_index("txn_id")
        assert out.loc["a", "txn_velocity_1h"] == 0
        assert out.loc["b", "txn_velocity_1h"] == 1  # a
        assert out.loc["c", "txn_velocity_1h"] == 2  # a, b
        assert out.loc["d", "txn_velocity_1h"] == 0  # a,b,c are >1h earlier
        assert out.loc["d", "txn_velocity_24h"] == 3  # a, b, c

    def test_dormancy_is_days_since_the_payers_previous_transaction(
        self, payer_history: pd.DataFrame
    ) -> None:
        out = HistoricalFeatures().fit_transform(payer_history).set_index("txn_id")
        assert pd.isna(out.loc["a", "payer_dormancy_days"])
        # e is at +3d; the payer's previous txn (d) is at +5h -> floor(2d 19h) = 2
        assert out.loc["e", "payer_dormancy_days"] == 2
        assert out.loc["b", "payer_dormancy_days"] == 0  # 10 minutes after a


class TestIsNewPayee:
    def test_true_the_first_time_a_payer_pays_a_payee(self, payer_history: pd.DataFrame) -> None:
        out = HistoricalFeatures().fit_transform(payer_history).set_index("txn_id")
        assert bool(out.loc["a", "is_new_payee"]) is True
        assert bool(out.loc["c", "is_new_payee"]) is False  # P -> X already seen (txn a)
        assert bool(out.loc["d", "is_new_payee"]) is True  # P -> Z is new


class TestFanIn:
    def test_counts_distinct_payers_to_a_payee_in_24h(self) -> None:
        ts = pd.Timestamp("2026-03-01")
        frame = _frame(
            [
                {"txn_id": "1", "timestamp": ts, "payer_vpa_hash": "A", "payee_vpa_hash": "MULE"},
                {
                    "txn_id": "2",
                    "timestamp": ts + pd.Timedelta(hours=1),
                    "payer_vpa_hash": "B",
                    "payee_vpa_hash": "MULE",
                },
                {
                    "txn_id": "3",
                    "timestamp": ts + pd.Timedelta(hours=2),
                    "payer_vpa_hash": "C",
                    "payee_vpa_hash": "MULE",
                },
                {
                    "txn_id": "4",
                    "timestamp": ts + pd.Timedelta(hours=3),
                    "payer_vpa_hash": "A",
                    "payee_vpa_hash": "MULE",
                },
            ]
        )
        out = HistoricalFeatures().fit_transform(frame).set_index("txn_id")
        assert out.loc["1", "beneficiary_fanin_24h"] == 0
        assert out.loc["3", "beneficiary_fanin_24h"] == 2  # A, B before it
        assert out.loc["4", "beneficiary_fanin_24h"] == 3  # A, B, C (distinct) before it


class TestLeakageAndDeterminism:
    def test_is_past_only_truncating_the_future_does_not_change_earlier_rows(self) -> None:
        frame = make_txn_frame(40)
        frame["timestamp"] = pd.date_range("2026-01-01", periods=40, freq="7min")
        frame["payer_vpa_hash"] = [f"P{i % 5}" for i in range(40)]
        frame["payee_vpa_hash"] = [f"Q{i % 7}" for i in range(40)]

        full = HistoricalFeatures().fit_transform(frame).set_index("txn_id")
        prefix = HistoricalFeatures().fit_transform(frame.iloc[:25]).set_index("txn_id")

        cols = list(HistoricalFeatures.produces)
        pd.testing.assert_frame_equal(full.loc[prefix.index, cols], prefix[cols])

    def test_transform_is_idempotent(self) -> None:
        frame = make_txn_frame(20)
        frame["payer_vpa_hash"] = [f"P{i % 3}" for i in range(20)]
        tr = HistoricalFeatures().fit(frame)
        once = tr.transform(frame)
        twice = tr.transform(tr.transform(frame))
        pd.testing.assert_frame_equal(once, twice)

    def test_permuting_the_label_does_not_change_features(self) -> None:
        frame = make_txn_frame(30)
        frame["payer_vpa_hash"] = [f"P{i % 4}" for i in range(30)]
        base = HistoricalFeatures().fit_transform(frame)[list(HistoricalFeatures.produces)]

        shuffled = frame.copy()
        shuffled["label"] = shuffled["label"].sample(frac=1.0, random_state=0).to_numpy()
        after = HistoricalFeatures().fit_transform(shuffled)[list(HistoricalFeatures.produces)]

        pd.testing.assert_frame_equal(base, after)

    def test_history_from_fit_is_used_when_transforming_a_later_frame(self) -> None:
        ts = pd.Timestamp("2026-01-01")
        train = _frame(
            [
                {"txn_id": "t1", "timestamp": ts, "payer_vpa_hash": "P", "payee_vpa_hash": "X"},
                {
                    "txn_id": "t2",
                    "timestamp": ts + pd.Timedelta(minutes=5),
                    "payer_vpa_hash": "P",
                    "payee_vpa_hash": "X",
                },
            ]
        )
        test = _frame(
            [
                {
                    "txn_id": "s1",
                    "timestamp": ts + pd.Timedelta(minutes=20),
                    "payer_vpa_hash": "P",
                    "payee_vpa_hash": "X",
                }
            ]
        )
        out = HistoricalFeatures().fit(train).transform(test).set_index("txn_id")
        assert out.loc["s1", "txn_velocity_1h"] == 2  # t1, t2 from fit history
        assert bool(out.loc["s1", "is_new_payee"]) is False

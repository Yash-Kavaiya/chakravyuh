"""Tests for the deterministic rail simulator — the legit-baseline generator."""

from __future__ import annotations

import pandas as pd

from chakravyuh.generate.rail_sim import RailSimulator
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.artifacts import DistSpec, SimSpec
from chakravyuh.schema.enums import Channel, Label, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.schema.records import CANONICAL_COLUMNS, validate_records


def _spec(**overrides: object) -> SimSpec:
    base: dict[str, object] = {
        "vector_id": "I1",
        "n_records": 300,
        "base_rate": 0.05,
        "rail": Rail.UPI,
        "channel_mix": {"COLLECT": 0.7, "INTENT": 0.3},
        "amount_dist": DistSpec(family="lognormal", params={"low": 500.0, "high": 30000.0}),
        "velocity_profile": {},
        "rng_seed": 11,
    }
    base.update(overrides)
    return SimSpec.model_validate(base)


class TestSimulate:
    def test_produces_the_requested_number_of_canonical_rows(self) -> None:
        df = RailSimulator().simulate(_spec(n_records=250))
        assert len(df) == 250
        assert set(CANONICAL_COLUMNS) <= set(df.columns)

    def test_output_passes_schema_validation(self) -> None:
        df = RailSimulator().simulate(_spec())
        validate_records(df)  # raises on any violation

    def test_every_row_is_labelled_legit(self) -> None:
        df = RailSimulator().simulate(_spec())
        assert (df["label"] == Label.LEGIT).all()
        assert (df["attack_class"] == "NONE").all()

    def test_is_deterministic_for_a_seed(self) -> None:
        a = RailSimulator().simulate(_spec(rng_seed=7))
        b = RailSimulator().simulate(_spec(rng_seed=7))
        pd.testing.assert_frame_equal(a, b)

    def test_a_different_seed_gives_different_rows(self) -> None:
        a = RailSimulator().simulate(_spec(rng_seed=1))
        b = RailSimulator().simulate(_spec(rng_seed=2))
        assert not a["amount"].equals(b["amount"])

    def test_rail_matches_the_spec(self) -> None:
        df = RailSimulator().simulate(_spec(rail=Rail.IMPS))
        assert (df["rail"] == Rail.IMPS).all()

    def test_channels_come_only_from_the_mix(self) -> None:
        df = RailSimulator().simulate(_spec(channel_mix={"QR": 1.0}))
        assert set(df["channel"].unique()) == {Channel.QR.value}

    def test_amounts_track_the_distribution_range(self) -> None:
        df = RailSimulator().simulate(
            _spec(amount_dist=DistSpec(family="lognormal", params={"low": 1000.0, "high": 5000.0}))
        )
        assert df["amount"].gt(0).all()
        assert 500 < df["amount"].median() < 12000

    def test_timestamps_are_in_the_recent_past(self) -> None:
        df = RailSimulator().simulate(_spec())
        now = pd.Timestamp.now()
        assert df["timestamp"].max() <= now
        assert df["timestamp"].min() >= now - pd.Timedelta(days=120)

    def test_entities_are_drawn_from_bounded_pools(self) -> None:
        df = RailSimulator().simulate(_spec(n_records=400))
        assert df["payer_vpa_hash"].nunique() < 400
        assert df["txn_id"].is_unique


def test_simulate_from_a_vector_derived_spec_validates() -> None:
    vector = AttackVector.model_validate(
        {
            "vector_id": "I3",
            "name": "mule",
            "taxonomy_ref": "A2.I3",
            "rail": Rail.IMPS,
            "channel": Channel.INTENT,
            "signature": {
                "beneficiary_fanin_24h": SignatureShift(
                    field="beneficiary_fanin_24h", direction="increase", magnitude=8.0, note="x"
                ),
            },
            "sim_params": {"base_rate": 0.06, "hop_count": 5},
        }
    )
    spec = spec_from_vector(vector, n_records=200, seed=3)
    validate_records(RailSimulator().simulate(spec))

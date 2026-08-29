"""SDV tabular synthesis — GaussianCopula fit on a small real reference, offline."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import pytest

from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.rail_sim import RailSimulator
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.generate.tabular import TabularSynthesizer
from chakravyuh.schema.enums import Channel, Label, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.schema.records import validate_records


def _spec(n: int = 200, seed: int = 1):  # type: ignore[no-untyped-def]
    vector = AttackVector.model_validate(
        {
            "vector_id": "I1",
            "name": "x",
            "taxonomy_ref": "A2.I1",
            "rail": Rail.UPI,
            "channel": Channel.INTENT,
            "signature": {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=3.0, note="x"
                )
            },
            "sim_params": {"base_rate": 0.1},
        }
    )
    return vector, spec_from_vector(vector, n_records=n, seed=seed)


def test_rejects_an_unknown_generator() -> None:
    with pytest.raises(ValueError, match="generator"):
        TabularSynthesizer("does-not-exist")


def test_gaussiancopula_sample_is_schema_valid_legit() -> None:
    _, spec = _spec(n=250)
    real = RailSimulator().simulate(spec)

    synth = TabularSynthesizer("gaussiancopula").fit(real)
    sample = synth.sample(120, seed=7)

    assert len(sample) == 120
    validate_records(sample)
    assert (sample["label"] == Label.LEGIT).all()
    assert set(sample["rail"].unique()) <= set(real["rail"].unique())


def test_sample_before_fit_raises() -> None:
    with pytest.raises(RuntimeError, match="fit"):
        TabularSynthesizer().sample(10)


@pytest.mark.slow
def test_assemble_on_a_gaussiancopula_baseline() -> None:
    vector, spec = _spec(n=400, seed=3)
    real = RailSimulator().simulate(spec.model_copy(update={"n_records": 300}))
    baseline = TabularSynthesizer("gaussiancopula").fit(real).sample(400, seed=3)

    batch = assemble_batch(vector, spec, baseline=baseline, generator="gaussiancopula")

    assert batch.generator == "gaussiancopula"
    fraud = batch.records[batch.records["label"] == Label.FRAUD]
    legit = batch.records[batch.records["label"] == Label.LEGIT]
    assert fraud["amount"].mean() > legit["amount"].mean()


@pytest.mark.slow
def test_gaussiancopula_fit_on_the_unified_fixture_dataset(tmp_path: Path) -> None:
    from chakravyuh.config import PROJECT_ROOT, Settings
    from chakravyuh.data.prepare import prepare_from_fixtures

    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    for name in ("ieee_cis_sample.csv", "ulb_sample.csv"):
        shutil.copy(PROJECT_ROOT / "data" / "fixtures" / name, fixtures / name)
    unified = pd.read_parquet(prepare_from_fixtures(Settings(data_dir=tmp_path)))

    sample = TabularSynthesizer("gaussiancopula").fit(unified).sample(150)
    validate_records(sample)

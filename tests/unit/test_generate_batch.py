"""Tests for persisting a synthetic batch (records.parquet + manifest.json)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.batch import batch_id_for, load_batch, write_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.artifacts import SyntheticBatchManifest
from chakravyuh.schema.enums import Channel, Rail
from chakravyuh.schema.genome import AttackVector, SignatureShift


def _vector() -> AttackVector:
    return AttackVector.model_validate(
        {
            "vector_id": "I3-FANOUT",
            "name": "mule fan-out",
            "taxonomy_ref": "A2.I3b",
            "rail": Rail.NEFT,
            "channel": Channel.INTENT,
            "signature": {
                "hop_index": SignatureShift(
                    field="hop_index", direction="increase", magnitude=5.0, note="x"
                )
            },
            "sim_params": {"base_rate": 0.1, "hop_count": 5},
        }
    )


@pytest.fixture
def written(tmp_path: Path) -> tuple[Path, SyntheticBatchManifest]:
    vector = _vector()
    spec = spec_from_vector(vector, n_records=300, seed=11)
    batch = assemble_batch(vector, spec)
    manifest = write_batch(batch, spec, round_id=2, out_root=tmp_path)
    return tmp_path, manifest


class TestBatchId:
    def test_is_deterministic_in_vector_round_and_seed(self) -> None:
        spec = spec_from_vector(_vector(), n_records=10, seed=11)
        assert batch_id_for(spec, 2) == batch_id_for(spec, 2)
        assert batch_id_for(spec, 2) != batch_id_for(spec, 3)


class TestWriteBatch:
    def test_writes_records_and_manifest_files(
        self, written: tuple[Path, SyntheticBatchManifest]
    ) -> None:
        root, manifest = written
        folder = root / manifest.batch_id
        assert (folder / "records.parquet").exists()
        assert (folder / "manifest.json").exists()

    def test_manifest_captures_the_batch_shape(
        self, written: tuple[Path, SyntheticBatchManifest]
    ) -> None:
        _, manifest = written
        assert manifest.vector_id == "I3-FANOUT"
        assert manifest.round_id == 2
        assert manifest.n_records == 300
        assert manifest.n_fraud > 0
        assert manifest.status == "GENERATED"
        assert manifest.sim_spec.rng_seed == 11


class TestLoadBatch:
    def test_round_trips_records_and_manifest(
        self, written: tuple[Path, SyntheticBatchManifest]
    ) -> None:
        root, manifest = written
        records, loaded = load_batch(root / manifest.batch_id)
        assert len(records) == manifest.n_records
        assert loaded == manifest

    def test_loaded_manifest_is_the_typed_model(
        self, written: tuple[Path, SyntheticBatchManifest]
    ) -> None:
        root, manifest = written
        _, loaded = load_batch(root / manifest.batch_id)
        assert isinstance(loaded, SyntheticBatchManifest)
        assert isinstance(load_batch(root / manifest.batch_id)[0], pd.DataFrame)

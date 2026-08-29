"""The synthetic batch artifact: ``<out>/<batch_id>/{records.parquet, manifest.json}``."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pandas as pd

from chakravyuh.generate.assemble import AssembledBatch
from chakravyuh.schema.artifacts import SimSpec, SyntheticBatchManifest

__all__ = ["batch_id_for", "load_batch", "write_batch"]

_RECORDS_FILE = "records.parquet"
_MANIFEST_FILE = "manifest.json"


def batch_id_for(spec: SimSpec, round_id: int) -> str:
    """Deterministic id from the vector, round and seed."""

    slug = re.sub(r"[^a-z0-9]+", "_", spec.vector_id.lower()).strip("_")
    return f"b_{slug}_r{round_id:03d}_s{spec.rng_seed}"


def write_batch(
    batch: AssembledBatch,
    spec: SimSpec,
    *,
    round_id: int,
    out_root: Path,
    created_at: dt.datetime | None = None,
) -> SyntheticBatchManifest:
    """Persist ``batch`` under ``out_root/<batch_id>/`` and return its manifest."""

    batch_id = batch_id_for(spec, round_id)
    folder = Path(out_root) / batch_id
    folder.mkdir(parents=True, exist_ok=True)
    batch.records.to_parquet(folder / _RECORDS_FILE, index=False)

    manifest = SyntheticBatchManifest(
        batch_id=batch_id,
        vector_id=spec.vector_id,
        round_id=round_id,
        sim_spec=spec,
        generator=batch.generator,
        n_records=len(batch.records),
        n_fraud=batch.n_fraud,
        fraud_rate=batch.fraud_rate,
        seed=spec.rng_seed,
        created_at=created_at or dt.datetime.now(dt.UTC),
    )
    (folder / _MANIFEST_FILE).write_text(manifest.model_dump_json(indent=2))
    return manifest


def load_batch(path: Path) -> tuple[pd.DataFrame, SyntheticBatchManifest]:
    """Read a batch folder back into its records frame and typed manifest."""

    folder = Path(path)
    records = pd.read_parquet(folder / _RECORDS_FILE)
    manifest = SyntheticBatchManifest.model_validate_json((folder / _MANIFEST_FILE).read_text())
    return records, manifest

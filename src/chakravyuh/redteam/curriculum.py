"""Turn the evasive samples from a round into a weighted retraining feedback set.

The curriculum is a schema-valid fraud batch plus a ``sample_weight`` column —
the Trainer up-weights these hard, currently-missed examples in the next round.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from chakravyuh.schema.records import validate_records

__all__ = ["CurriculumBatch", "build_curriculum", "load_curriculum"]

_RECORDS_FILE = "records.parquet"
_MANIFEST_FILE = "manifest.json"


@dataclass(frozen=True)
class CurriculumBatch:
    batch_id: str
    folder: Path
    n_records: int


def build_curriculum(
    rows: pd.DataFrame,
    *,
    round_id: int,
    out_root: Path,
    weight: float = 3.0,
    parent_vector_ids: list[str] | None = None,
) -> CurriculumBatch:
    """Validate ``rows``, attach ``sample_weight``, and persist the batch."""

    if rows.empty:
        raise ValueError("curriculum feedback set is empty — nothing evaded")

    validated = validate_records(rows).copy()
    validated["sample_weight"] = float(weight)

    batch_id = f"curriculum_r{round_id:03d}"
    folder = Path(out_root) / batch_id
    folder.mkdir(parents=True, exist_ok=True)
    validated.to_parquet(folder / _RECORDS_FILE, index=False)

    manifest = {
        "batch_id": batch_id,
        "round_id": round_id,
        "n_records": len(validated),
        "weight": float(weight),
        "parent_vector_ids": sorted(set(parent_vector_ids or [])),
        "created_at": dt.datetime.now(dt.UTC).isoformat(),
    }
    (folder / _MANIFEST_FILE).write_text(json.dumps(manifest, indent=2))
    return CurriculumBatch(batch_id=batch_id, folder=folder, n_records=len(validated))


def load_curriculum(folder: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    folder = Path(folder)
    records = pd.read_parquet(folder / _RECORDS_FILE)
    manifest = json.loads((folder / _MANIFEST_FILE).read_text())
    return records, manifest

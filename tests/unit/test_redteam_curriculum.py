"""Tests for the active-learning curriculum feedback set."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from chakravyuh.redteam.curriculum import build_curriculum, load_curriculum
from chakravyuh.schema.records import validate_records
from tests.fixtures.factories import make_txn_frame


def _evasive(n: int = 30) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    df = make_txn_frame(n, label="FRAUD", attack_class="I3")
    df["amount"] = rng.uniform(50, 2000, n).round(2)
    return df


def test_writes_a_schema_valid_weighted_feedback_set(tmp_path: Path) -> None:
    batch = build_curriculum(_evasive(), round_id=2, out_root=tmp_path, parent_vector_ids=["I3"])

    records = pd.read_parquet(batch.folder / "records.parquet")
    assert (batch.folder / "manifest.json").exists()
    assert "sample_weight" in records.columns
    assert (records["sample_weight"] > 0).all()
    validate_records(records.drop(columns=["sample_weight"]))


def test_round_trips_records_and_manifest(tmp_path: Path) -> None:
    batch = build_curriculum(_evasive(25), round_id=3, out_root=tmp_path, weight=5.0)
    records, manifest = load_curriculum(batch.folder)
    assert len(records) == 25
    assert manifest["round_id"] == 3
    assert manifest["n_records"] == 25
    assert manifest["weight"] == pytest.approx(5.0)
    assert manifest["batch_id"] == batch.batch_id


def test_batch_id_encodes_the_round(tmp_path: Path) -> None:
    a = build_curriculum(_evasive(), round_id=1, out_root=tmp_path)
    assert "r001" in a.batch_id


def test_empty_feedback_set_is_rejected(tmp_path: Path) -> None:
    empty = make_txn_frame(0, label="FRAUD", attack_class="I3")
    with pytest.raises(ValueError, match="empty"):
        build_curriculum(empty, round_id=1, out_root=tmp_path)

"""`chakra train baseline` end-to-end on a prepared dataset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from typer.testing import CliRunner

from chakravyuh.cli import app
from chakravyuh.data.prepare import UNIFIED_RELPATH
from chakravyuh.detect.model import Detector
from chakravyuh.schema.artifacts import ModelCard
from tests.fixtures.factories import make_labelled_frame


def test_train_baseline_writes_metrics_and_loadable_artifacts(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    interim = tmp_path / UNIFIED_RELPATH
    interim.parent.mkdir(parents=True)
    make_labelled_frame(600, fraud_rate=0.2, seed=3).to_parquet(interim, index=False)

    monkeypatch.setenv("CHAKRA_DATA_DIR", str(tmp_path))
    out = tmp_path / "model"

    result = CliRunner().invoke(app, ["train", "baseline", "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert "PR-AUC" in result.output

    metrics = pd.read_json(out / "metrics.json", typ="series", precise_float=True)
    assert 0.0 <= metrics["pr_auc"] <= 1.0

    card = Detector.load_card(out)
    assert isinstance(card, ModelCard)
    assert card.metrics["pr_auc"] == metrics["pr_auc"]

    detector = Detector.load(out)
    proba = detector.predict_proba(make_labelled_frame(50, seed=7))
    assert proba.shape == (50,)


def test_train_rejects_unknown_target(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    interim = tmp_path / UNIFIED_RELPATH
    interim.parent.mkdir(parents=True)
    make_labelled_frame(120, seed=1).to_parquet(interim, index=False)
    monkeypatch.setenv("CHAKRA_DATA_DIR", str(tmp_path))

    result = CliRunner().invoke(app, ["train", "gnn"])
    assert result.exit_code != 0

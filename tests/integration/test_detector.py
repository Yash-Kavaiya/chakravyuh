"""End-to-end: train the baseline detector on fixtures, evaluate, explain, round-trip."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from chakravyuh.detect.model import Detector
from chakravyuh.detect.train import ModelConfig, train_detector
from chakravyuh.schema.artifacts import ReasonCode
from chakravyuh.schema.records import CANONICAL_COLUMNS
from tests.fixtures.factories import make_labelled_frame

_FAST_CFG = ModelConfig(xgb={"n_estimators": 60, "max_depth": 4, "learning_rate": 0.2})


@pytest.fixture(scope="module")
def trained() -> Detector:
    train = make_labelled_frame(700, fraud_rate=0.18, seed=1)
    return train_detector(train, cfg=_FAST_CFG, git_sha="testsha")


@pytest.fixture(scope="module")
def holdout() -> object:
    return make_labelled_frame(300, fraud_rate=0.18, seed=99)


class TestTraining:
    def test_predict_proba_is_a_probability_vector(self, trained: Detector, holdout) -> None:  # type: ignore[no-untyped-def]
        proba = trained.predict_proba(holdout)
        assert proba.shape == (len(holdout),)
        assert proba.min() >= 0.0 and proba.max() <= 1.0

    def test_learns_a_signal_above_prevalence(self, trained: Detector, holdout) -> None:  # type: ignore[no-untyped-def]
        metrics = trained.evaluate(holdout)
        assert metrics.pr_auc > metrics.prevalence + 0.1
        assert metrics.recall_at_1pct_fpr >= 0.0
        assert set(metrics.per_class_recall) <= {"I1"}

    def test_threshold_holds_roughly_to_the_fpr_budget(self, trained: Detector, holdout) -> None:  # type: ignore[no-untyped-def]
        proba = trained.predict_proba(holdout)
        y = (holdout["label"].astype(str) == "FRAUD").to_numpy()
        realised_fpr = (proba[~y] >= trained.threshold).mean()
        assert realised_fpr <= 0.05  # calibration slice is small; generous bound


class TestExplanations:
    def test_reason_codes_are_plain_language(self, trained: Detector, holdout) -> None:  # type: ignore[no-untyped-def]
        codes = trained.explain(holdout.head(3), top_k=4)
        assert len(codes) == 3
        assert all(len(row) == 4 for row in codes)
        flat = [c for row in codes for c in row]
        assert all(isinstance(c, ReasonCode) for c in flat)
        # no raw snake_case schema names leak into analyst-facing text
        raw_names = [c for c in [*CANONICAL_COLUMNS, "txn_velocity_1h", "amount_log1p"] if "_" in c]
        assert not any(name in c.feature_label for c in flat for name in raw_names)


class TestPersistence:
    def test_save_then_load_reproduces_predictions(  # type: ignore[no-untyped-def]
        self,
        trained: Detector,
        holdout,
        tmp_path: Path,
    ) -> None:
        card = trained.save(tmp_path / "m")
        assert (tmp_path / "m" / "booster.json").exists()
        assert (tmp_path / "m" / "card.json").exists()
        assert card.n_features == len(trained.feature_spec.columns)

        reloaded = Detector.load(tmp_path / "m")
        np.testing.assert_allclose(
            reloaded.predict_proba(holdout), trained.predict_proba(holdout), atol=1e-9
        )
        assert reloaded.threshold == trained.threshold

    def test_onnx_matches_the_raw_booster(self, trained: Detector, holdout) -> None:  # type: ignore[no-untyped-def]
        onnx = pytest.importorskip("onnxruntime")
        try:
            payload = trained.onnx_bytes()
        except Exception as exc:
            pytest.skip(f"xgboost->onnx conversion unavailable: {exc}")

        x = trained._design_matrix(holdout).to_numpy("float32")
        sess = onnx.InferenceSession(payload, providers=["CPUExecutionProvider"])
        outputs = sess.run(None, {"input": x})
        onnx_proba = np.asarray(outputs[1])[:, 1]
        np.testing.assert_allclose(onnx_proba, trained.raw_proba(holdout), atol=1e-4)


def test_train_completes_on_the_unified_fixture_dataset(tmp_path: Path) -> None:
    import shutil

    from chakravyuh.config import PROJECT_ROOT, Settings
    from chakravyuh.data.prepare import prepare_from_fixtures

    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    for name in ("ieee_cis_sample.csv", "ulb_sample.csv"):
        shutil.copy(PROJECT_ROOT / "data" / "fixtures" / name, fixtures / name)
    import pandas as pd

    unified = pd.read_parquet(prepare_from_fixtures(Settings(data_dir=tmp_path)))

    detector = train_detector(unified, cfg=_FAST_CFG)
    proba = detector.predict_proba(unified)
    assert proba.shape == (len(unified),)

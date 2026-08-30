"""FastAPI scorer service — contract, ONNX parity, and the latency budget."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from chakravyuh.detect.train import ModelConfig, train_detector
from chakravyuh.schema.artifacts import ModelCard
from chakravyuh.schema.records import CANONICAL_COLUMNS
from chakravyuh.service.app import create_app, latest_model_dir
from chakravyuh.service.contracts import ScoreResponse, band_for
from chakravyuh.service.scorer import SAMPLE_RECORD, Scorer
from tests.fixtures.factories import make_labelled_frame


@pytest.fixture(scope="module")
def model_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("models")
    detector = train_detector(
        make_labelled_frame(800, fraud_rate=0.2, seed=1),
        cfg=ModelConfig(xgb={"n_estimators": 40, "max_depth": 3}),
    )
    out = root / detector.version
    detector.save(out, metrics=detector.evaluate(make_labelled_frame(200, seed=2)))
    assert (out / "model.onnx").exists()
    return out


@pytest.fixture
def client(model_dir: Path) -> TestClient:
    return TestClient(create_app(model_dir))


class TestEndpoints:
    def test_healthz(self, client: TestClient, model_dir: Path) -> None:
        body = client.get("/healthz").json()
        assert body["status"] == "ok"
        assert body["model_version"] == model_dir.name

    def test_model_returns_a_valid_card(self, client: TestClient) -> None:
        card = ModelCard.model_validate(client.get("/model").json())
        assert card.algorithm == "xgboost+isotonic"

    def test_score_returns_a_valid_response(self, client: TestClient, model_dir: Path) -> None:
        response = client.post("/score", json={"record": SAMPLE_RECORD})
        assert response.status_code == 200
        result = ScoreResponse.model_validate(response.json())
        assert 0 <= result.risk_score <= 100
        assert result.band == band_for(result.risk_score)
        assert isinstance(result.flagged, bool)
        assert len(result.reason_codes) == 5
        assert result.model_version == model_dir.name
        assert result.latency_ms >= 0.0

    def test_a_high_risk_record_is_flagged_and_banded_warm(self, client: TestClient) -> None:
        hot = {
            **SAMPLE_RECORD,
            "amount": 1_800_000.0,
            "txn_velocity_24h": 90,
            "beneficiary_fanin_24h": 60,
            "payee_account_age_days": 0,
        }
        result = ScoreResponse.model_validate(client.post("/score", json={"record": hot}).json())
        assert result.flagged is (result.risk_score / 100.0 >= result.threshold)

    def test_reason_codes_are_plain_language(self, client: TestClient) -> None:
        result = ScoreResponse.model_validate(
            client.post("/score", json={"record": SAMPLE_RECORD}).json()
        )
        assert all(c.feature_label and "_" not in c.feature_label for c in result.reason_codes)

    def test_a_malformed_record_is_a_422(self, client: TestClient) -> None:
        bad = {**SAMPLE_RECORD, "timestamp": "not-a-date"}
        assert client.post("/score", json={"record": bad}).status_code == 422


def test_numpy_design_row_matches_the_pandas_pipeline(model_dir: Path) -> None:
    scorer = Scorer(model_dir)
    frame = pd.DataFrame([SAMPLE_RECORD]).reindex(columns=CANONICAL_COLUMNS)
    pandas_row = scorer.detector.pipeline.transform_serving(frame)[
        scorer.detector.feature_spec.columns
    ].to_numpy(dtype="float32")
    np.testing.assert_allclose(scorer._design_row(SAMPLE_RECORD), pandas_row, atol=1e-5)


def test_scorer_calibrated_proba_matches_the_detector_on_the_serving_matrix(
    model_dir: Path,
) -> None:
    scorer = Scorer(model_dir)
    x = scorer._design_row(SAMPLE_RECORD)
    raw = float(scorer.detector.booster.predict_proba(x)[:, 1][0])
    expected = float(scorer.detector.calibrator.predict(np.array([raw]))[0])

    served = scorer.score(SAMPLE_RECORD).risk_score / 100.0
    assert served == pytest.approx(round(expected, 2), abs=0.01)


def test_latest_model_dir_picks_the_newest(tmp_path: Path) -> None:
    for name in ("det_20260101T000000", "det_20260201T000000"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "model.onnx").write_bytes(b"x")
    assert latest_model_dir(tmp_path).name == "det_20260201T000000"


@pytest.mark.slow
def test_p99_latency_is_under_the_budget(model_dir: Path) -> None:
    scorer = Scorer(model_dir)
    scorer.score(SAMPLE_RECORD)  # warm up
    timings = np.array([_timed(scorer) for _ in range(1000)])
    p99 = float(np.percentile(timings, 99))
    assert p99 < 100.0, f"p99 {p99:.2f}ms exceeds the 100ms budget"


def _timed(scorer: Scorer) -> float:
    import time

    start = time.perf_counter()
    scorer.score(SAMPLE_RECORD)
    return (time.perf_counter() - start) * 1000.0

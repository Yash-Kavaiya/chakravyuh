"""End-to-end: a real detector, the evasion engine, a schema-valid curriculum."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.deterministic import EvasionAgentDet, TrainerAgent
from chakravyuh.agents.tasks import EvasionTask, TrainTask
from chakravyuh.detect.train import ModelConfig, train_detector
from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.redteam.curriculum import load_curriculum
from chakravyuh.redteam.evasion import EvasionContext, EvasionEngine
from chakravyuh.schema.artifacts import EvasionResult
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.schema.records import validate_records
from tests.fixtures.factories import make_labelled_frame

pytestmark = pytest.mark.slow


def _vector() -> AttackVector:
    return AttackVector.model_validate(
        {
            "vector_id": "I6",
            "name": "big transfer scam",
            "taxonomy_ref": "A2.I6",
            "rail": "UPI",
            "channel": "INTENT",
            "signature": {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=1.3, note="x"
                ),
            },
            "sim_params": {"base_rate": 0.25},
        }
    )


def test_engine_runs_against_a_real_detector_and_any_curriculum_is_schema_valid(
    tmp_path: Path,
) -> None:
    vector = _vector()
    train = assemble_batch(vector, spec_from_vector(vector, n_records=1500, seed=1)).records
    detector = train_detector(train, cfg=ModelConfig(xgb={"n_estimators": 60, "max_depth": 3}))

    result = EvasionEngine().run(
        detector,
        [vector],
        EvasionContext(
            round_id=2, rng=np.random.default_rng(3), n_per_vector=400, out_root=tmp_path
        ),
    )

    assert isinstance(result, EvasionResult)
    assert result.probes > 0
    assert 0.0 <= result.evasion_rate <= 1.0
    if result.curriculum_batch_id is not None:
        records, manifest = load_curriculum(tmp_path / result.curriculum_batch_id)
        validate_records(records.drop(columns=["sample_weight"]))
        assert manifest["round_id"] == 2


def test_evasion_agent_engine_path_returns_an_evasion_result(tmp_path: Path) -> None:
    frame = make_labelled_frame(700, fraud_rate=0.2, seed=1)
    ctx = AgentContext(
        run_id="r",
        round_id=1,
        workdir=tmp_path,
        config={"model": {"xgb": {"n_estimators": 40, "max_depth": 3}}},
    )
    card = TrainerAgent().act(TrainTask(frame=frame), ctx)
    model_dir = tmp_path / "models" / card.model_version

    result = EvasionAgentDet().run(EvasionTask(model_dir=model_dir, vectors=[_vector()]), ctx)
    assert result.ok is True, result.events[-1].payload
    assert isinstance(result.output, EvasionResult)
    assert result.output.probes > 0

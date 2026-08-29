"""The Fidelity Auditor agent runs the full gate and returns a FidelityReport."""

from __future__ import annotations

from pathlib import Path

import pytest

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.deterministic import FidelityAuditorAgent
from chakravyuh.agents.tasks import AuditTask
from chakravyuh.generate.assemble import assemble_batch
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.schema.artifacts import FidelityReport
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.telemetry import TelemetryBus

pytestmark = pytest.mark.slow


def test_fidelity_auditor_emits_a_report(tmp_path: Path) -> None:
    vector = AttackVector.model_validate(
        {
            "vector_id": "I1",
            "name": "collect scam",
            "taxonomy_ref": "A2.I1",
            "rail": "UPI",
            "channel": "COLLECT",
            "signature": {
                "amount": SignatureShift(
                    field="amount", direction="increase", magnitude=2.0, note="x"
                )
            },
            "sim_params": {"base_rate": 0.08},
        }
    )
    real = assemble_batch(vector, spec_from_vector(vector, n_records=700, seed=1)).records
    batch = assemble_batch(vector, spec_from_vector(vector, n_records=700, seed=2)).records

    ctx = AgentContext(
        run_id="r",
        round_id=2,
        workdir=tmp_path,
        telemetry=TelemetryBus(tmp_path / "events.jsonl", run_id="r"),
        config={"model": {"xgb": {"n_estimators": 50, "max_depth": 3}}},
    )
    result = FidelityAuditorAgent().run(
        AuditTask(real=real, batch=batch, batch_id="b_i1_r000_s2"), ctx
    )

    assert result.ok is True, result.events[-1].payload
    assert isinstance(result.output, FidelityReport)
    assert result.output.round_id == 2
    assert result.output.batch_id == "b_i1_r000_s2"
    assert [e.kind for e in result.events] == ["agent_start", "agent_end"]

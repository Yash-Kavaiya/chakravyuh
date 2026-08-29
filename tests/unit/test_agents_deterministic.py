"""Per-role contract tests: each deterministic agent returns its typed output
and emits telemetry."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from chakravyuh.agents.base import AgentContext
from chakravyuh.agents.deterministic import (
    CriticAgent,
    EvasionAgentDet,
    FeatureSmithAgent,
    GrounderAgent,
    PolicyExplainAgent,
    RefereeAgent,
    ScenarioArchitectAgent,
    ScoutAgent,
    SynthesistAgent,
    TrainerAgent,
)
from chakravyuh.agents.tasks import (
    ArchitectTask,
    EvasionTask,
    PolicyTask,
    RefereeTask,
    SynthesisTask,
    TrainTask,
)
from chakravyuh.detect.metrics import evaluate
from chakravyuh.generate.spec import spec_from_vector
from chakravyuh.genome.seed import seed_store
from chakravyuh.genome.store import GenomeStore
from chakravyuh.schema.artifacts import (
    EvasionResult,
    FeatureSpec,
    ModelCard,
    ReasonCode,
    RoundMetrics,
    SimSpec,
    SyntheticBatchManifest,
)
from chakravyuh.schema.genome import AttackVector, SignatureShift
from chakravyuh.telemetry import TelemetryBus, read_events
from tests.fixtures.factories import make_labelled_frame


def _ctx(tmp_path: Path, **kw: Any) -> AgentContext:
    bus = TelemetryBus(tmp_path / "events.jsonl", run_id="run_t")
    return AgentContext(run_id="run_t", round_id=1, telemetry=bus, workdir=tmp_path, **kw)


def _vector(vector_id: str = "I1", **overrides: object) -> AttackVector:
    base: dict[str, object] = {
        "vector_id": vector_id,
        "name": vector_id,
        "taxonomy_ref": f"A2.{vector_id}",
        "rail": "UPI",
        "channel": "INTENT",
        "signature": {
            "amount": SignatureShift(field="amount", direction="increase", magnitude=3.0, note="x"),
        },
        "sim_params": {"base_rate": 0.15},
        "impact": 0.6,
        "plausibility": 0.6,
        "novelty": 0.5,
    }
    base.update(overrides)
    return AttackVector.model_validate(base)


def _assert_telemetry(result: object) -> None:
    kinds = [e.kind for e in result.events]  # type: ignore[attr-defined]
    assert kinds[0] == "agent_start" and kinds[-1] == "agent_end"
    assert result.ok is True, result.events[-1].payload  # type: ignore[attr-defined]


class TestIdentify:
    def test_scout_reads_the_threat_intel_into_speculative_vectors(self, tmp_path: Path) -> None:
        result = ScoutAgent().run(None, _ctx(tmp_path))
        _assert_telemetry(result)
        assert len(result.output) >= 2
        assert all(isinstance(v, AttackVector) and v.speculative for v in result.output)

    def test_scout_returns_empty_when_the_feed_is_missing(self, tmp_path: Path) -> None:
        ctx = _ctx(tmp_path, config={"threat_intel_path": str(tmp_path / "absent.yaml")})
        assert ScoutAgent().run(None, ctx).output == []

    def test_scout_skips_malformed_candidates_and_logs_the_count(self, tmp_path: Path) -> None:
        feed = tmp_path / "intel.yaml"
        feed.write_text(
            "candidates:\n"
            "  - {vector_id: OK, name: ok, taxonomy_ref: A2.I1, rail: UPI, channel: INTENT,\n"
            "     signature: {}}\n"
            "  - {vector_id: BAD, name: bad, taxonomy_ref: A2.I1, rail: NOPE, channel: INTENT,\n"
            "     signature: {}}\n"
        )
        ctx = _ctx(tmp_path, config={"threat_intel_path": str(feed)})
        result = ScoutAgent().run(None, ctx)
        assert [v.vector_id for v in result.output] == ["OK"]
        logged = read_events(tmp_path / "events.jsonl")
        assert any(e.kind == "skipped_candidates" and e.payload["n"] == 1 for e in logged)

    def test_grounder_keeps_valid_candidates_and_drops_the_rest(self, tmp_path: Path) -> None:
        good = _vector("I1").model_dump(mode="json")
        bad = {**good, "vector_id": "BROKEN", "rail": "NOT_A_RAIL"}
        result = GrounderAgent().run([good, bad], _ctx(tmp_path))
        _assert_telemetry(result)
        assert [v.vector_id for v in result.output] == ["I1"]
        assert result.output[0].speculative is True

    def test_critic_ranks_by_priority_descending(self, tmp_path: Path) -> None:
        lo = _vector("lo", impact=0.1, plausibility=0.1, novelty=0.1)
        hi = _vector("hi", impact=0.9, plausibility=0.9, novelty=0.9)
        result = CriticAgent().run([lo, hi], _ctx(tmp_path))
        _assert_telemetry(result)
        assert [v.vector_id for v in result.output] == ["hi", "lo"]
        assert result.output[0].rank > result.output[1].rank


class TestGenerate:
    def test_scenario_architect_emits_a_simspec(self, tmp_path: Path) -> None:
        result = ScenarioArchitectAgent().run(
            ArchitectTask(vector=_vector("I3"), n_records=800), _ctx(tmp_path)
        )
        _assert_telemetry(result)
        assert isinstance(result.output, SimSpec)
        assert result.output.n_records == 800
        assert result.output.vector_id == "I3"

    def test_synthesist_writes_a_batch_and_returns_its_manifest(self, tmp_path: Path) -> None:
        vector = _vector("I1")
        spec = spec_from_vector(vector, n_records=300, seed=1)
        result = SynthesistAgent().run(SynthesisTask(vector=vector, spec=spec), _ctx(tmp_path))
        _assert_telemetry(result)
        assert isinstance(result.output, SyntheticBatchManifest)
        assert (tmp_path / "synthetic" / result.output.batch_id / "records.parquet").exists()


class TestDefend:
    def test_feature_smith_returns_a_fitted_feature_spec(self, tmp_path: Path) -> None:
        frame = make_labelled_frame(200, fraud_rate=0.2, seed=1)
        result = FeatureSmithAgent().run(frame, _ctx(tmp_path))
        _assert_telemetry(result)
        assert isinstance(result.output, FeatureSpec)
        assert result.output.columns

    def test_trainer_trains_persists_and_returns_a_model_card(self, tmp_path: Path) -> None:
        ctx = _ctx(tmp_path, config={"model": {"xgb": {"n_estimators": 40, "max_depth": 3}}})
        frame = make_labelled_frame(600, fraud_rate=0.2, seed=1)
        result = TrainerAgent().run(TrainTask(frame=frame), ctx)
        _assert_telemetry(result)
        assert isinstance(result.output, ModelCard)
        assert (tmp_path / "models" / result.output.model_version / "card.json").exists()


class TestArbitrate:
    def test_referee_scores_a_round_and_records_recall(self, tmp_path: Path) -> None:
        genome = GenomeStore(tmp_path / "g.duckdb")
        seed_store(genome)
        ctx = _ctx(tmp_path, genome=genome)

        y = [0] * 80 + [1] * 20
        scores = [0.1] * 80 + [0.9] * 15 + [0.2] * 5
        metrics = evaluate(y, scores, fpr_budget=0.01)
        task = RefereeTask(
            detector_version="det_x",
            genome_version=genome.version,
            metrics=metrics,
            evasion=EvasionResult(round_id=1, probes=20, evasion_rate=0.25),
            fidelity_pass_rate=1.0,
            focus_vector_ids=["I1", "I3"],
        )
        result = RefereeAgent().run(task, ctx)
        _assert_telemetry(result)
        assert isinstance(result.output, RoundMetrics)
        assert result.output.round_id == 1
        assert result.output.evasion_rate == pytest.approx(0.25)
        assert genome.recall_history("I1")  # recall was recorded
        assert len(result.output.focus_next) <= 3


@pytest.fixture(scope="module")
def trained(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, pd.DataFrame]:
    workdir = tmp_path_factory.mktemp("trained")
    ctx = AgentContext(
        run_id="r",
        round_id=0,
        workdir=workdir,
        config={"model": {"xgb": {"n_estimators": 40, "max_depth": 3}}},
    )
    frame = make_labelled_frame(700, fraud_rate=0.2, seed=1)
    card = TrainerAgent().act(TrainTask(frame=frame), ctx)
    return workdir / "models" / card.model_version, frame


class TestPolicyAndEvasion:
    def test_policy_explain_returns_plain_language_reason_codes(
        self, trained: tuple[Path, pd.DataFrame], tmp_path: Path
    ) -> None:
        model_dir, frame = trained
        task = PolicyTask(model_dir=model_dir, sample=frame.head(3), top_k=4)
        result = PolicyExplainAgent().run(task, _ctx(tmp_path))
        _assert_telemetry(result)
        assert len(result.output) == 3
        assert all(isinstance(c, ReasonCode) for row in result.output for c in row)

    def test_evasion_agent_measures_the_miss_rate(
        self, trained: tuple[Path, pd.DataFrame], tmp_path: Path
    ) -> None:
        model_dir, frame = trained
        result = EvasionAgentDet().run(
            EvasionTask(model_dir=model_dir, batch=frame), _ctx(tmp_path)
        )
        _assert_telemetry(result)
        assert isinstance(result.output, EvasionResult)
        assert 0.0 <= result.output.evasion_rate <= 1.0
        assert result.output.probes == int((frame["label"].astype(str) == "FRAUD").sum())

    def test_evasion_agent_on_a_fraud_free_batch_reports_nothing(
        self, trained: tuple[Path, pd.DataFrame], tmp_path: Path
    ) -> None:
        model_dir, frame = trained
        legit_only = frame[frame["label"].astype(str) == "LEGIT"]
        result = EvasionAgentDet().run(
            EvasionTask(model_dir=model_dir, batch=legit_only), _ctx(tmp_path)
        )
        assert result.output.probes == 0
        assert result.output.evasion_rate == 0.0

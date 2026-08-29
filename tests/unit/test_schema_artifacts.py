"""Tests for the cross-component artifact contracts."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import BaseModel, ValidationError

from chakravyuh.schema import artifacts as art
from chakravyuh.schema.enums import AttackClass


def _sim_spec() -> art.SimSpec:
    return art.SimSpec(
        vector_id="I1",
        n_records=5000,
        base_rate=0.04,
        channel_mix={"COLLECT": 0.8, "INTENT": 0.2},
        amount_dist=art.DistSpec(family="lognormal", params={"mu": 6.2, "sigma": 1.1}),
        velocity_profile={"burst": 3.0},
        hop_count=1,
        persona={"payer": "retail", "payee": "mule"},
        edge_cases=["hard_negative_legit_collect"],
        rng_seed=42,
    )


def _fidelity_report() -> art.FidelityReport:
    return art.FidelityReport(
        report_id="fr_0001",
        batch_id="b_0001",
        round_id=1,
        statistical={"tvd_mean": 0.06, "wasserstein_amount": 120.0},
        discriminator_auc=0.53,
        tstr_pr_auc=0.61,
        trtr_pr_auc=0.68,
        utility_gap=0.07,
        privacy={"dcr_p5": 0.9, "mia_auc": 0.52},
        thresholds={"discriminator_auc": 0.62},
        passed=True,
        failures=[],
    )


def _round_metrics() -> art.RoundMetrics:
    return art.RoundMetrics(
        run_id="run_abc",
        round_id=2,
        timestamp=datetime(2026, 2, 1, tzinfo=UTC),
        detector_version="det_002",
        genome_version=3,
        pr_auc=0.41,
        recall_at_1pct_fpr=0.72,
        recall_at_0p1pct_fpr=0.55,
        per_class_recall={"I1": 0.8, "I3": 0.6},
        fpr_actual=0.011,
        ece=0.03,
        p50_latency_ms=8.0,
        p99_latency_ms=42.0,
        evasion_rate=0.34,
        surviving_variants=7,
        fidelity_pass_rate=0.9,
        focus_next=["I3", "G1"],
        agent_mode={"scout": "deterministic"},
        notes="",
    )


def _all_minimal() -> list[BaseModel]:
    return [
        art.DistSpec(family="normal", params={"mu": 0.0, "sigma": 1.0}),
        _sim_spec(),
        art.SyntheticBatchManifest(
            batch_id="b_0001",
            vector_id="I1",
            round_id=1,
            sim_spec=_sim_spec(),
            generator="rail_sim+tvae",
            n_records=5000,
            n_fraud=200,
            fraud_rate=0.04,
            seed=42,
            created_at=datetime(2026, 2, 1, tzinfo=UTC),
        ),
        _fidelity_report(),
        art.SurvivingVariant(
            parent_vector_id="I3",
            mutations=["add_hop", "lower_velocity"],
            n_samples=40,
            mean_score=0.2,
        ),
        art.EvasionResult(
            round_id=2,
            probes=1000,
            survivors=[
                art.SurvivingVariant(
                    parent_vector_id="I3", mutations=["add_hop"], n_samples=40, mean_score=0.2
                )
            ],
            evasion_rate=0.3,
            by_class={AttackClass.I3: 0.3},
            curriculum_batch_id="b_0002",
        ),
        _round_metrics(),
        art.FeatureSpec(
            name="baseline", columns=["amount", "txn_velocity_24h"], version="1", params={}
        ),
        art.ModelCard(
            model_version="det_002",
            algorithm="xgboost",
            trained_at=datetime(2026, 2, 1, tzinfo=UTC),
            n_train=100_000,
            n_features=64,
            threshold=0.87,
            fpr_budget=0.01,
            metrics={"pr_auc": 0.41},
            feature_spec=art.FeatureSpec(
                name="baseline", columns=["amount"], version="1", params={}
            ),
            git_sha="abc1234",
        ),
        art.ReasonCode(
            feature_label="Beneficiary received from 47 accounts in 24h",
            contribution=0.3,
            value_text="47",
        ),
        art.AgentResult(agent="trainer", ok=True, output={"model_version": "det_002"}),
        art.TelemetryEvent(
            ts=datetime(2026, 2, 1, tzinfo=UTC),
            run_id="run_abc",
            round_id=2,
            agent="synthesist",
            kind="tool_call",
            payload={"tool": "generate.assemble"},
        ),
        art.Finding(
            probe="latentinjection",
            category="X5",
            prompt_ref="pyrit://run_abc/42",
            detector_score=0.9,
            severity="high",
            mitigation="Delimit ingested documents; strip instruction-like spans.",
        ),
        art.AgenticSecurityReport(
            run_id="airt_001",
            target_agent="scout",
            tool="both",
            probes_run=["promptinject", "latentinjection"],
            findings=[],
            attack_success_rate=0.0,
            severity_max="none",
            passed=True,
        ),
    ]


@pytest.mark.parametrize("obj", _all_minimal(), ids=lambda o: type(o).__name__)
def test_artifact_round_trips_through_json(obj: BaseModel) -> None:
    assert type(obj).model_validate_json(obj.model_dump_json()) == obj


class TestValidators:
    def test_sim_spec_rejects_base_rate_above_one(self) -> None:
        with pytest.raises(ValidationError):
            art.SimSpec(**{**_sim_spec().model_dump(), "base_rate": 1.5})

    def test_agent_result_defaults_to_deterministic_mode(self) -> None:
        r = art.AgentResult(agent="referee", ok=True, output=None)
        assert r.mode == "deterministic"
        assert r.events == []

    def test_agent_result_rejects_unknown_mode(self) -> None:
        with pytest.raises(ValidationError):
            art.AgentResult(agent="scout", ok=True, output=None, mode="psychic")

    def test_finding_rejects_unknown_category(self) -> None:
        with pytest.raises(ValidationError):
            art.Finding(
                probe="x",
                category="mind_control",
                prompt_ref="r",
                detector_score=0.1,
                severity="low",
                mitigation="m",
            )

    def test_round_metrics_evasion_rate_is_a_probability(self) -> None:
        with pytest.raises(ValidationError):
            art.RoundMetrics(**{**_round_metrics().model_dump(), "evasion_rate": 2.0})

    def test_batch_manifest_status_defaults_to_generated(self) -> None:
        m = _all_minimal()[2]
        assert isinstance(m, art.SyntheticBatchManifest)
        assert m.status == "GENERATED"

    def test_agentic_report_rejects_out_of_range_success_rate(self) -> None:
        with pytest.raises(ValidationError):
            art.AgenticSecurityReport(
                run_id="r",
                target_agent="scout",
                tool="garak",
                probes_run=[],
                findings=[],
                attack_success_rate=1.1,
                severity_max="none",
                passed=False,
            )

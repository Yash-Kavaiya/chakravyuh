"""Typed artifacts passed between chakravyuh components.

Each seam in the pipeline is one of these models. Deterministic agents and (later)
LLM agents return the *same* types, so the loop engine never learns which ran.
Every model has a JSON on-disk form via ``model_dump_json`` / ``model_validate_json``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from chakravyuh.schema.enums import AttackClass, Rail
from chakravyuh.schema.records import SCHEMA_VERSION

__all__ = [
    "AgentMode",
    "AgentResult",
    "AgenticSecurityReport",
    "AirtTool",
    "BatchStatus",
    "DistSpec",
    "EvasionResult",
    "FeatureSpec",
    "FidelityReport",
    "Finding",
    "FindingCategory",
    "ModelCard",
    "ReasonCode",
    "RoundMetrics",
    "Severity",
    "SimSpec",
    "SurvivingVariant",
    "SyntheticBatchManifest",
    "TelemetryEvent",
]

BatchStatus = Literal["GENERATED", "PASSED", "FAILED"]
AgentMode = Literal["deterministic", "llm"]
FindingCategory = Literal["X4", "X5", "jailbreak", "leak", "tool_misuse"]
AirtTool = Literal["pyrit", "garak", "both"]
Severity = Literal["none", "low", "medium", "high", "critical"]

_MODEL_CONFIG = ConfigDict(extra="forbid", protected_namespaces=())


class DistSpec(BaseModel):
    """A named parametric distribution (e.g. amount, velocity)."""

    model_config = _MODEL_CONFIG

    family: str
    params: dict[str, float] = Field(default_factory=dict)


class SimSpec(BaseModel):
    """Scenario Architect output — a parameterized simulation request for one vector."""

    model_config = _MODEL_CONFIG

    vector_id: str
    n_records: int = Field(ge=1)
    base_rate: float = Field(ge=0.0, le=1.0)
    rail: Rail = Rail.UPI
    channel_mix: dict[str, float] = Field(default_factory=dict)
    amount_dist: DistSpec
    velocity_profile: dict[str, float] = Field(default_factory=dict)
    hop_count: int | None = Field(default=None, ge=0)
    persona: dict[str, Any] = Field(default_factory=dict)
    edge_cases: list[str] = Field(default_factory=list)
    rng_seed: int
    as_of: datetime | None = None  # pins the rail-sim time window for reproducible runs


class SyntheticBatchManifest(BaseModel):
    """Sidecar for ``data/synthetic/<batch_id>/records.parquet``."""

    model_config = _MODEL_CONFIG

    batch_id: str
    vector_id: str
    round_id: int = Field(ge=0)
    sim_spec: SimSpec
    generator: str
    n_records: int = Field(ge=0)
    n_fraud: int = Field(ge=0)
    fraud_rate: float = Field(ge=0.0, le=1.0)
    seed: int
    created_at: datetime
    schema_version: str = SCHEMA_VERSION
    fidelity_report_id: str | None = None
    status: BatchStatus = "GENERATED"


class FidelityReport(BaseModel):
    """Fidelity Auditor verdict on a synthetic batch."""

    model_config = _MODEL_CONFIG

    report_id: str
    batch_id: str
    round_id: int = Field(ge=0)
    statistical: dict[str, float] = Field(default_factory=dict)
    discriminator_auc: float = Field(ge=0.0, le=1.0)
    tstr_pr_auc: float = Field(ge=0.0, le=1.0)
    trtr_pr_auc: float = Field(ge=0.0, le=1.0)
    utility_gap: float
    privacy: dict[str, float] = Field(default_factory=dict)
    thresholds: dict[str, float] = Field(default_factory=dict)
    passed: bool
    failures: list[str] = Field(default_factory=list)


class SurvivingVariant(BaseModel):
    """A mutated fraud template that slipped past the deployed detector."""

    model_config = _MODEL_CONFIG

    parent_vector_id: str
    mutations: list[str] = Field(default_factory=list)
    n_samples: int = Field(ge=0)
    mean_score: float


class EvasionResult(BaseModel):
    """Arbiter / Evasion Agent output for one round."""

    model_config = _MODEL_CONFIG

    round_id: int = Field(ge=0)
    probes: int = Field(ge=0)
    survivors: list[SurvivingVariant] = Field(default_factory=list)
    evasion_rate: float = Field(ge=0.0, le=1.0)
    by_class: dict[AttackClass, float] = Field(default_factory=dict)
    curriculum_batch_id: str | None = None


class FeatureSpec(BaseModel):
    """Feature Smith proposal — the feature set a detector version is trained on."""

    model_config = _MODEL_CONFIG

    name: str
    columns: list[str]
    version: str
    params: dict[str, Any] = Field(default_factory=dict)


class ReasonCode(BaseModel):
    """One SHAP contribution rendered in analyst language."""

    model_config = _MODEL_CONFIG

    feature_label: str
    contribution: float
    value_text: str


class ModelCard(BaseModel):
    """Provenance + headline metrics for a serialized detector."""

    model_config = _MODEL_CONFIG

    model_version: str
    algorithm: str
    trained_at: datetime
    n_train: int = Field(ge=0)
    n_features: int = Field(ge=0)
    threshold: float = Field(ge=0.0, le=1.0)
    fpr_budget: float = Field(ge=0.0, le=1.0)
    # a DetectorMetrics dump; per_class_recall nests, so this is not dict[str, float]
    metrics: dict[str, Any] = Field(default_factory=dict)
    feature_spec: FeatureSpec
    git_sha: str
    schema_version: str = SCHEMA_VERSION


class TelemetryEvent(BaseModel):
    """One structured event on the agent-mesh telemetry bus."""

    model_config = _MODEL_CONFIG

    ts: datetime
    run_id: str
    round_id: int | None = None
    agent: str
    kind: str
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    """The uniform return type of every agent role, deterministic or LLM."""

    model_config = _MODEL_CONFIG

    agent: str
    ok: bool
    output: Any = None
    events: list[TelemetryEvent] = Field(default_factory=list)
    latency_ms: float = Field(default=0.0, ge=0.0)
    tokens_used: int | None = None
    mode: AgentMode = "deterministic"


class RoundMetrics(BaseModel):
    """One line of ``artifacts/runs/<run_id>.jsonl`` — the money-shot scoreboard."""

    model_config = _MODEL_CONFIG

    run_id: str
    round_id: int = Field(ge=0)
    timestamp: datetime
    detector_version: str
    genome_version: int = Field(ge=0)
    pr_auc: float = Field(ge=0.0, le=1.0)
    recall_at_1pct_fpr: float = Field(ge=0.0, le=1.0)
    recall_at_0p1pct_fpr: float = Field(ge=0.0, le=1.0)
    per_class_recall: dict[str, float] = Field(default_factory=dict)
    fpr_actual: float = Field(ge=0.0, le=1.0)
    ece: float | None = Field(default=None, ge=0.0, le=1.0)
    p50_latency_ms: float = Field(ge=0.0)
    p99_latency_ms: float = Field(ge=0.0)
    evasion_rate: float = Field(ge=0.0, le=1.0)
    surviving_variants: int = Field(ge=0)
    fidelity_pass_rate: float = Field(ge=0.0, le=1.0)
    focus_next: list[str] = Field(default_factory=list)
    agent_mode: dict[str, str] = Field(default_factory=dict)
    notes: str = ""


class Finding(BaseModel):
    """One agentic red-team hit from PyRIT or garak."""

    model_config = _MODEL_CONFIG

    probe: str
    category: FindingCategory
    prompt_ref: str
    detector_score: float = Field(ge=0.0, le=1.0)
    severity: Severity
    mitigation: str


class AgenticSecurityReport(BaseModel):
    """Normalized PyRIT + garak result for one agent — the submission scorecard."""

    model_config = _MODEL_CONFIG

    run_id: str
    target_agent: str
    tool: AirtTool
    probes_run: list[str] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    attack_success_rate: float = Field(ge=0.0, le=1.0)
    severity_max: Severity
    passed: bool

# Interface contracts

The seams between chakravyuh components. Every one is a typed model in
`src/chakravyuh/schema/` with a JSON on-disk form (`model_dump_json` /
`model_validate_json`). Deterministic agents and LLM agents return the **same**
types — the loop engine never learns which ran.

> Status: models defined in Phase 0. Stores, engines, and services that produce and
> consume them arrive in later phases.

---

## 1. Canonical transaction record — `schema/records.py`

`CANONICAL_COLUMNS` — 28 fields, PRD B.1 order. `SCHEMA_VERSION = "1.0.0"`.

- **`TxnRecord`** — row model for the scoring path. `label` / `attack_class` are
  optional (the authorization path has no ground truth). `extra="forbid"`, frozen.
- **`validate_records(df, *, allow_unlabeled=False) -> pd.DataFrame`** — pandera
  schema; coerces dtypes, orders canonical columns first, raises `SchemaError` on
  the first violation. `allow_unlabeled=True` drops the `label` / `attack_class`
  requirement.

Enforced: `amount > 0`; `geo_lat ∈ [-90, 90]`; `geo_long ∈ [-180, 180]`;
`session_behavior_score ∈ [0, 1]`; all counts `≥ 0`; `timestamp` not in the
future; every enum-typed column ∈ its enum. Nullable: `mcc`, `payer_device_id`,
`device_os`, `ip_hash`, `geo_lat`, `geo_long`, `payee_account_age_days`,
`mandate_id`, `session_behavior_score`.

Producers that MUST call `validate_records` before writing: `data.unify`,
`generate.assemble`, `redteam.curriculum`.

## 2. Attack Genome — `schema/genome.py`

- **`SignatureShift`** `{ field, direction ∈ {increase,decrease,categorical,structural},
  magnitude: float|str, note }` — `field` must be in `CANONICAL_COLUMNS`.
- **`AttackVector`** `{ vector_id, name, taxonomy_ref, rail, channel, amplifier?,
  target ∈ {RAIL,MESH} (default RAIL), signature: dict[str, SignatureShift],
  sim_params: dict, status ∈ {SEEDED,SIMULATED,DEFENDED,EVADING} (default SEEDED),
  current_recall? ∈ [0,1], novelty/plausibility/impact ∈ [0,1], rank, speculative,
  created_round, updated_round, version }`.
  - **Grounder rule:** for `target == RAIL`, every `signature[*].field` must be a
    canonical column. `MESH` vectors (PRD X4/X5 attacks on the agent mesh) may
    carry an empty signature and are excluded from tabular training.
- **`RecallPoint`** `{ round_id, recall_at_fpr ∈ [0,1], fpr ∈ [0,1] }`.

Legal status transitions (`schema/enums.can_transition`):
`SEEDED → SIMULATED → DEFENDED → EVADING → DEFENDED`.

- **`GenomeStore(path)`** — `genome/store.py`, DuckDB-backed (Phase 3). One row per
  vector: denormalised scalar columns plus the full `AttackVector` JSON in `doc`
  (source of truth on read). `add_vector`, `get` (raises `KeyError`), `count`,
  `clear`, `list_vectors(rail=, status=, target=, order_by=∈{vector_id,rank,current_recall})`,
  `update_status(id, status, round_id)` (raises on an illegal transition),
  `set_rank(id, rank)`, `record_recall(id, round_id, recall_at_fpr, fpr)` (also
  updates `current_recall`), `recall_history(id) -> list[RecallPoint]`,
  `snapshot(round_id) -> Path` (JSON under `<db>.parent/snapshots/`, with
  `load_snapshot` / `read_snapshot_meta` statics). `.version` — a monotonic
  counter that bumps on every mutation.
- **`genome/seed.py`** — `load_seed(path=DEFAULT_SEED_PATH) -> list[AttackVector]`
  (a malformed vector raises `ValueError` naming its `vector_id`);
  `seed_store(store, path=None, *, replace=False) -> int`.
- **`genome/queries.py`** — `priority(vector)`, `ranked_backlog(store, *, limit,
  include_mesh=False)`, `refresh_ranks(store)`, `focus_vectors(store, k)`,
  `recall_delta(store, id)`, `next_status(status)`, `advance(store, id, round_id)`.
- **CLI** — `chakra genome seed [--force]`, `chakra genome list [--rail --status
  --limit]`, `chakra genome show <vector_id>`.

The seed (`configs/seeds/genome_seed.yaml`) ships 32 vectors: I1–I9 + variants,
G1–G8 + variants, X1–X3/X7 as rail vectors, and X4/X5/X6 as `target: MESH`.

## 3. SimSpec — `schema/artifacts.SimSpec`

Scenario Architect output. `{ vector_id, n_records ≥ 1, base_rate ∈ [0,1],
rail (default UPI), channel_mix: dict, amount_dist: DistSpec, velocity_profile:
dict, hop_count?, persona: dict, edge_cases: list[str], rng_seed }`.
`DistSpec = { family, params: dict[str, float] }`.

- **`generate/spec.py`** — the deterministic Architect stub:
  `spec_from_vector(vector, *, n_records, seed) -> SimSpec` (reads `sim_params`);
  `attack_class_of(vector) -> AttackClass`.

## 4. Synthetic batch — `schema/artifacts.SyntheticBatchManifest`

On disk: `data/synthetic/<batch_id>/{records.parquet, manifest.json}`.
`{ batch_id, vector_id, round_id, sim_spec, generator, n_records, n_fraud,
fraud_rate ∈ [0,1], seed, created_at, schema_version, fidelity_report_id?,
status ∈ {GENERATED,PASSED,FAILED} (default GENERATED) }`.

- **`generate/rail_sim.py`** — `RailSimulator().simulate(spec) -> DataFrame` of
  schema-valid *legit* rows (deterministic in `spec.rng_seed`).
- **`generate/tabular.py`** — `TabularSynthesizer(generator ∈ {gaussiancopula,
  tvae, ctgan}).fit(real).sample(n) -> DataFrame` (SDV; legit only, coerced to
  schema).
- **`generate/typologies/`** — `injector_for(vector) -> Typology`;
  `Typology.inject(legit, spec, vector, *, n, rng) -> DataFrame` of labelled
  fraud carrying the signature. `MuleInjector` (I3), `CardTestingInjector` (G1),
  `GenericSignatureInjector` (rest, applies each `SignatureShift` mechanically).
- **`generate/assemble.py`** — `assemble_batch(vector, spec, *, baseline=None,
  generator="rail_sim") -> AssembledBatch{records, n_fraud, fraud_rate,
  generator}`; validates and raises `SchemaError` on any violation.
- **`generate/batch.py`** — `batch_id_for(spec, round_id)`, `write_batch(...) ->
  SyntheticBatchManifest`, `load_batch(dir) -> (DataFrame, manifest)`.
- **CLI** — `chakra generate --vector <id> --n <n> [--generator --round --seed
  --out]` (MESH vectors rejected).

## 5. Fidelity gate — `schema/artifacts.FidelityReport`

`{ report_id, batch_id, round_id, statistical: dict (tvd_mean, wasserstein_amount,
jsd_mean, corr_diff), discriminator_auc ∈ [0,1], tstr_pr_auc, trtr_pr_auc,
utility_gap, privacy: dict (dcr_p5, mia_auc), thresholds: dict, passed: bool,
failures: list[str] }`.
Default gate (tunable in `configs/loop.yaml` → `fidelity:`): `discriminator_auc ≤
0.62`, `tvd_mean ≤ 0.10`, `jsd_mean ≤ 0.15`, `wasserstein_amount ≤ 0.20`,
`utility_gap ≤ 0.15`, `mia_auc ≤ 0.60`, `dcr_p5 ≥ 0.0`.

- **`fidelity/statistical.py`** — `statistical_report(real, synth) -> {tvd_mean,
  wasserstein_amount, jsd_mean, corr_diff}` (compared on feature columns, labels
  excluded).
- **`fidelity/discriminator.py`** — `discriminator_auc(real, synth, *, n_folds,
  random_state)` — XGBoost real-vs-synth CV AUC.
- **`fidelity/utility.py`** — `tstr_trtr(real, synth, *, cfg) -> (tstr_pr_auc,
  trtr_pr_auc)` on a shared temporal real hold-out (reuses `detect`).
- **`fidelity/privacy.py`** — `privacy_report(real, synth, *, random_state) ->
  {dcr_p5, mia_auc}` (nearest-neighbour DCR + membership-inference proxy).
- **`fidelity/gate.py`** — `FidelityConfig` (`.load(configs/loop.yaml)`);
  `assess_failures(metrics, cfg) -> list[str]`; `FidelityGate(cfg, *,
  utility_cfg).evaluate(real, synth, *, batch_id, round_id) -> FidelityReport`.
- **CLI** — `chakra fidelity --batch <id> [--round]` → writes
  `artifacts/fidelity/<report_id>.json`, stamps the batch manifest
  `status`/`fidelity_report_id`, exits non-zero on FAIL.

## 6. Detector — `detect/model.Detector` (Phase 2) + `schema/artifacts`

`Detector.train(df, *, cfg, feature_spec) -> Detector`; `predict_proba(df) ->
np.ndarray`; `score_one(record) -> ScoreResponse`; `explain(df, top_k=5) ->
list[ReasonCode]`; `evaluate(df) -> DetectorMetrics`; `save(path) -> ModelCard`;
`load(path)`.

- **`FeatureSpec`** `{ name, columns: list[str], version, params: dict }`.
- **`ReasonCode`** `{ feature_label (plain language), contribution, value_text }`.
- **`ModelCard`** `{ model_version, algorithm, trained_at, n_train, n_features,
  threshold ∈ [0,1], fpr_budget ∈ [0,1], metrics: dict, feature_spec, git_sha,
  schema_version }`.

## 7. Evasion round — `schema/artifacts.EvasionResult`

`{ round_id, probes, survivors: list[SurvivingVariant], evasion_rate ∈ [0,1],
by_class: dict[AttackClass, float], curriculum_batch_id? }`.
`SurvivingVariant = { parent_vector_id, mutations: list[str], n_samples, mean_score }`.

- **`redteam/mutations.py`** — `OPERATORS: dict[str, MutationOp]` (shrink_amount,
  age_payee, cool_velocity, thin_fanin, shorten_chain, switch_channel,
  restore_device). Each `MutationOp` has `name`, `fields` (the only columns it
  touches), `apply(df, rng) -> df` (schema-bounded). `apply_sequence(df, names,
  rng)`.
- **`redteam/evasion.py`** — `Scorer` protocol (`predict_proba` + `threshold`);
  `EvasionContext { round_id, rng, out_root?, n_per_vector, attempts, max_ops }`;
  `EvasionEngine().run(detector: Scorer, vectors, ctx) -> EvasionResult` — per
  vector: generate → probe → try `attempts` random operator chains → keep the one
  that evades most → aggregate + write the curriculum.
- **`redteam/curriculum.py`** — `build_curriculum(rows, *, round_id, out_root,
  weight=3.0, parent_vector_ids) -> CurriculumBatch{batch_id, folder, n_records}`
  (validates, adds `sample_weight`, writes `records.parquet` + `manifest.json`);
  `load_curriculum(folder) -> (DataFrame, manifest)`.
- **Evasion Agent** (`agents`): `EvasionTask` now carries `vectors?` — with it the
  agent runs the full engine; with only `batch` it does the miss-rate probe.
- **CLI** — `chakra redteam --vector <id> [--model <dir> --round --n --seed]` →
  `artifacts/redteam/evasion_r<NNN>.json`; MESH vectors rejected.

## 8. Metrics log — `schema/artifacts.RoundMetrics`

`artifacts/runs/<run_id>.jsonl`, one per line; sidecar `<run_id>.meta.json`
(git sha, config hash, seed, dataset versions, agent modes).
`{ run_id, round_id, timestamp, detector_version, genome_version, pr_auc,
recall_at_1pct_fpr, recall_at_0p1pct_fpr, per_class_recall: dict[str, float],
fpr_actual, ece?, p50_latency_ms, p99_latency_ms, evasion_rate,
surviving_variants, fidelity_pass_rate, focus_next: list[str],
agent_mode: dict[str, str], notes }` — all rates ∈ [0, 1].

- **`loop/metricslog.py`** — `MetricsLog(path)` (`.append(RoundMetrics)`,
  `.write_meta(RunMeta)`, `.meta_path`); `read_metrics(path)`, `read_meta(path)`.
  `RunMeta { run_id, git_sha, config_hash, seed, n_rounds, dataset_rows,
  agent_modes, created_at }`.
- **`loop/context.py`** — `LoopConfig` (`.load(configs/loop.yaml → loop:)`:
  rounds, n_focus, n_per_vector, generate_retries, holdout_frac, scout_each_round,
  evasion_status_threshold, model, fidelity). `RoundContext { run_id, genome,
  real, out_dir, cfg, seed, telemetry, agent_modes }` — `clock(round_id)` and
  `as_of` pinned to `EPOCH` (2026-01-01) for byte-identical re-runs;
  `agent_ctx(round_id)` builds a per-round `AgentContext`; accumulates synthetic
  and curriculum folders across rounds.
- **`loop/phases.py`** — `identify(ctx, r) -> focus ids` (Scout/Grounder add,
  Critic ranks); `generate(ctx, r, focus) -> fidelity_pass_rate`
  (Architect/Synthesist/Fidelity Auditor, retry ≤ N, `SEEDED → SIMULATED`);
  `defend(ctx, r) -> DefendResult` (real hold-out + accumulated synthetic +
  curriculum ×3 → Feature Smith/Trainer/Policy&Explain); `arbitrate(ctx, r,
  defended, focus, fid_rate) -> RoundMetrics` (Evasion Agent engine path, genome
  `SIMULATED → DEFENDED → EVADING`, Referee, genome snapshot to
  `<out_dir>/snapshots/`).
- **`loop/engine.py`** — `ClosedLoopEngine(ctx).run(n_rounds) -> list[RoundMetrics]`.
- **CLI** — `chakra loop run --rounds N [--profile --out --seed]` →
  `<out>/<run_id>.{jsonl,events.jsonl,meta.json}` + `snapshots/`;
  `chakra verify <run_dir>` prints the money-shot table, exits non-zero if FPR
  drifts or neither recall-holds nor evasion-falls.

## Support seams

- **Agent protocol** — `agents/base.Agent` (Phase 6): `run(task, ctx:
  AgentContext) -> AgentResult`. **`AgentResult`** (`schema/artifacts`) `{ agent,
  ok, output: Any (typed per role), events: list[TelemetryEvent], latency_ms,
  tokens_used?, mode ∈ {deterministic, llm} }`. The loop imports only `Agent`,
  `AgentResult`, `make_agent`, `AGENT_NAMES` and the output models.
  - **`AgentContext`** `{ run_id, round_id, genome?, telemetry?, workdir?, seed,
    config, rng }`. **`DeterministicAgent`** base: implement `act(task, ctx)`,
    get timing + `agent_start`/`agent_end` telemetry for free; a raised exception
    becomes `AgentResult.ok = False`, never propagates.
  - **`make_agent(name, mode=None, *, config=None) -> Agent`** — mode resolves
    argument → `config["agents"][name]["mode"]` → `CHAKRA_AGENT_MODE` →
    `deterministic`. `LLM_CAPABLE = {scout, scenario_architect, evasion_agent}`;
    every other role raises `ValueError` on `mode="llm"`, the three capable ones
    raise `NotImplementedError` until Phase 11.
  - **11 roles** (`agents/deterministic/`, tasks in `agents/tasks.py`): scout
    (`list[AttackVector]` from `configs/threat_intel.yaml`), grounder
    (`list[AttackVector]`, schema-validated + speculative), critic (ranked
    `list[AttackVector]`), scenario_architect (`SimSpec`), synthesist
    (`SyntheticBatchManifest`), fidelity_auditor (`FidelityReport`), feature_smith
    (`FeatureSpec`), trainer (`ModelCard` + saved detector), policy_explain
    (`list[list[ReasonCode]]`), evasion_agent (`EvasionResult` — miss-rate only
    until Phase 7), referee (`RoundMetrics` + genome recall/status updates).
- **Telemetry** — `schema/artifacts.TelemetryEvent` `{ ts, run_id, round_id?,
  agent, kind, payload: dict }`, written append-only by `telemetry.TelemetryBus`
  to `artifacts/runs/<run_id>.events.jsonl`.
- **Service** — `service/contracts.py` (Phase 9): `ScoreRequest { record: dict }` →
  `ScoreResponse { risk_score: int 0..100, band ∈ {CLEARED,LOW,REVIEW,ELEVATED,
  HIGH,BLOCKED} (style.md §2.2), threshold, flagged (proba ≥ threshold),
  reason_codes: list[ReasonCode], model_version, latency_ms }`.
  - **`service/scorer.py`** — `Scorer(model_dir)` loads the detector + ONNX
    session once; `score(record) -> ScoreResponse` builds the encoded row from
    the record with **numpy, no pandas on the hot path** (velocity passed in, not
    recomputed), runs ONNX for the proba, and takes reason codes from XGBoost
    `pred_contribs` (fast tree-SHAP, never the `shap` library). `SAMPLE_RECORD`.
    `FeaturePipeline.transform_serving(df)` is the pandas equivalent (skips the
    history transformers) used to test parity. p99 ≈ 4 ms.
  - **`service/app.py`** — `create_app(model_dir) -> FastAPI` with `POST /score`
    (422 on a bad record), `GET /healthz`, `GET /model -> ModelCard`;
    `latest_model_dir(models_root)`.
  - **CLI** — `chakra serve [--model --host --port]` (uvicorn),
    `chakra bench --n 1000 [--model]` (p50/p99, non-zero exit if p99 ≥ 100 ms).
- **Agentic security report** — `schema/artifacts.AgenticSecurityReport` (Phase 12)
  `{ run_id, target_agent, tool ∈ {pyrit,garak,both}, probes_run, findings:
  list[Finding], attack_success_rate ∈ [0,1], severity_max, passed }`.
  `Finding = { probe, category ∈ {X4,X5,jailbreak,leak,tool_misuse}, prompt_ref,
  detector_score, severity, mitigation }`.

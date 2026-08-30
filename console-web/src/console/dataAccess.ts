/** Read-only loader of a completed run log. Screens never parse JSON themselves. */

import { riskBand } from "./style";
import type {
  AttackVector,
  Band,
  GenomeStatus,
  GenomeTarget,
  ReasonCode,
  RecallPoint,
  RoundMetrics,
  RunLog,
  RunMeta,
  ScoreVerdict,
  SignatureShift,
} from "./types";

export const DEFAULT_RUN_URL = "/fixtures/run.json";

function asRecord(value: unknown, label: string): Record<string, unknown> {
  if (value === null || typeof value !== "object" || Array.isArray(value)) {
    throw new Error(`expected object for ${label}`);
  }
  return value as Record<string, unknown>;
}

function asString(value: unknown, label: string): string {
  if (typeof value !== "string") throw new Error(`expected string for ${label}`);
  return value;
}

function asNumber(value: unknown, label: string): number {
  if (typeof value !== "number" || Number.isNaN(value)) {
    throw new Error(`expected number for ${label}`);
  }
  return value;
}

function asBool(value: unknown, label: string): boolean {
  if (typeof value !== "boolean") throw new Error(`expected boolean for ${label}`);
  return value;
}

function asArray(value: unknown, label: string): unknown[] {
  if (!Array.isArray(value)) throw new Error(`expected array for ${label}`);
  return value;
}

const BANDS = new Set<Band>(["CLEARED", "LOW", "REVIEW", "ELEVATED", "HIGH", "BLOCKED"]);
const STATUSES = new Set<GenomeStatus>(["SEEDED", "SIMULATED", "DEFENDED", "EVADING"]);

export function parseRoundMetrics(raw: unknown): RoundMetrics {
  const o = asRecord(raw, "RoundMetrics");
  const perClassRaw = asRecord(o.per_class_recall ?? {}, "per_class_recall");
  const per_class_recall: Record<string, number> = {};
  for (const [k, v] of Object.entries(perClassRaw)) per_class_recall[k] = asNumber(v, `per_class_recall.${k}`);
  const agentRaw = asRecord(o.agent_mode ?? {}, "agent_mode");
  const agent_mode: Record<string, string> = {};
  for (const [k, v] of Object.entries(agentRaw)) agent_mode[k] = asString(v, `agent_mode.${k}`);
  return {
    run_id: asString(o.run_id, "run_id"),
    round_id: asNumber(o.round_id, "round_id"),
    timestamp: asString(o.timestamp, "timestamp"),
    detector_version: asString(o.detector_version, "detector_version"),
    genome_version: asNumber(o.genome_version, "genome_version"),
    pr_auc: asNumber(o.pr_auc, "pr_auc"),
    recall_at_1pct_fpr: asNumber(o.recall_at_1pct_fpr, "recall_at_1pct_fpr"),
    recall_at_0p1pct_fpr: asNumber(o.recall_at_0p1pct_fpr, "recall_at_0p1pct_fpr"),
    per_class_recall,
    fpr_actual: asNumber(o.fpr_actual, "fpr_actual"),
    ece: o.ece === null || o.ece === undefined ? null : asNumber(o.ece, "ece"),
    p50_latency_ms: asNumber(o.p50_latency_ms, "p50_latency_ms"),
    p99_latency_ms: asNumber(o.p99_latency_ms, "p99_latency_ms"),
    evasion_rate: asNumber(o.evasion_rate, "evasion_rate"),
    surviving_variants: asNumber(o.surviving_variants, "surviving_variants"),
    fidelity_pass_rate: asNumber(o.fidelity_pass_rate, "fidelity_pass_rate"),
    focus_next: asArray(o.focus_next ?? [], "focus_next").map((v, i) => asString(v, `focus_next[${i}]`)),
    agent_mode,
    notes: typeof o.notes === "string" ? o.notes : "",
  };
}

export function parseMetricsJsonl(text: string): RoundMetrics[] {
  return text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, i) => {
      try {
        return parseRoundMetrics(JSON.parse(line) as unknown);
      } catch (err) {
        throw new Error(`jsonl line ${i + 1}: ${(err as Error).message}`);
      }
    });
}

export function parseRunMeta(raw: unknown): RunMeta {
  const o = asRecord(raw, "RunMeta");
  const modesRaw = asRecord(o.agent_modes ?? {}, "agent_modes");
  const agent_modes: Record<string, string> = {};
  for (const [k, v] of Object.entries(modesRaw)) agent_modes[k] = asString(v, `agent_modes.${k}`);
  return {
    run_id: asString(o.run_id, "run_id"),
    git_sha: asString(o.git_sha, "git_sha"),
    config_hash: asString(o.config_hash, "config_hash"),
    seed: asNumber(o.seed, "seed"),
    n_rounds: asNumber(o.n_rounds, "n_rounds"),
    dataset_rows: asNumber(o.dataset_rows, "dataset_rows"),
    agent_modes,
    created_at: asString(o.created_at, "created_at"),
  };
}

function parseRecallPoint(raw: unknown): RecallPoint {
  const o = asRecord(raw, "RecallPoint");
  return {
    round_id: asNumber(o.round_id, "round_id"),
    recall_at_fpr: asNumber(o.recall_at_fpr, "recall_at_fpr"),
    fpr: asNumber(o.fpr, "fpr"),
  };
}

function parseShift(raw: unknown): SignatureShift {
  const o = asRecord(raw, "SignatureShift");
  const mag = o.magnitude;
  if (typeof mag !== "number" && typeof mag !== "string") {
    throw new Error("signature magnitude must be number or string");
  }
  return {
    field: asString(o.field, "field"),
    direction: asString(o.direction, "direction"),
    magnitude: mag,
    note: asString(o.note, "note"),
  };
}

export function parseAttackVector(raw: unknown): AttackVector {
  const o = asRecord(raw, "AttackVector");
  const status = asString(o.status, "status") as GenomeStatus;
  if (!STATUSES.has(status)) throw new Error(`unknown genome status ${status}`);
  const target = (typeof o.target === "string" ? o.target : "RAIL") as GenomeTarget;
  const sigRaw = asRecord(o.signature ?? {}, "signature");
  const signature: Record<string, SignatureShift> = {};
  for (const [k, v] of Object.entries(sigRaw)) signature[k] = parseShift(v);
  return {
    vector_id: asString(o.vector_id, "vector_id"),
    name: asString(o.name, "name"),
    taxonomy_ref: asString(o.taxonomy_ref, "taxonomy_ref"),
    rail: asString(o.rail, "rail"),
    channel: asString(o.channel, "channel"),
    amplifier: o.amplifier === null || o.amplifier === undefined ? null : asString(o.amplifier, "amplifier"),
    target,
    signature,
    sim_params: asRecord(o.sim_params ?? {}, "sim_params"),
    status,
    current_recall:
      o.current_recall === null || o.current_recall === undefined
        ? null
        : asNumber(o.current_recall, "current_recall"),
    recall_history: asArray(o.recall_history ?? [], "recall_history").map(parseRecallPoint),
    novelty: asNumber(o.novelty ?? 0, "novelty"),
    plausibility: asNumber(o.plausibility ?? 0, "plausibility"),
    impact: asNumber(o.impact ?? 0, "impact"),
    rank: asNumber(o.rank ?? 0, "rank"),
  };
}

function parseReasonCode(raw: unknown): ReasonCode {
  const o = asRecord(raw, "ReasonCode");
  return {
    feature_label: asString(o.feature_label, "feature_label"),
    contribution: asNumber(o.contribution, "contribution"),
    value_text: asString(o.value_text, "value_text"),
  };
}

export function parseScoreVerdict(raw: unknown): ScoreVerdict {
  const o = asRecord(raw, "ScoreVerdict");
  const score = asNumber(o.risk_score, "risk_score");
  let band = asString(o.band, "band") as Band;
  if (!BANDS.has(band)) throw new Error(`unknown band ${band}`);
  const expected = riskBand(score);
  if (band !== expected) {
    band = expected;
  }
  return {
    txn_id: asString(o.txn_id, "txn_id"),
    timestamp: asString(o.timestamp, "timestamp"),
    rail: asString(o.rail, "rail"),
    channel: asString(o.channel, "channel"),
    amount: asNumber(o.amount, "amount"),
    payer_vpa_hash: asString(o.payer_vpa_hash, "payer_vpa_hash"),
    payee_vpa_hash: asString(o.payee_vpa_hash, "payee_vpa_hash"),
    attack_class: asString(o.attack_class, "attack_class"),
    risk_score: score,
    band,
    flagged: asBool(o.flagged, "flagged"),
    reason_codes: asArray(o.reason_codes ?? [], "reason_codes").map(parseReasonCode),
    latency_ms: asNumber(o.latency_ms, "latency_ms"),
    round_id: asNumber(o.round_id, "round_id"),
    model_version: asString(o.model_version ?? "", "model_version"),
  };
}

export function parseRunLog(raw: unknown): RunLog {
  const o = asRecord(raw, "RunLog");
  return {
    meta: parseRunMeta(o.meta),
    rounds: asArray(o.rounds, "rounds").map(parseRoundMetrics),
    genome: asArray(o.genome, "genome").map(parseAttackVector),
    verdicts: asArray(o.verdicts, "verdicts").map(parseScoreVerdict),
  };
}

export async function loadRunLog(url: string = DEFAULT_RUN_URL): Promise<RunLog> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`failed to load run log ${url}: ${res.status}`);
  return parseRunLog(await res.json());
}

export function assembleRunLog(
  meta: unknown,
  rounds: unknown,
  genome: unknown,
  verdicts: unknown,
): RunLog {
  return parseRunLog({ meta, rounds, genome, verdicts });
}

/** Types matching the Python schema contracts consumed by Chakra Console. */

export type Band = "CLEARED" | "LOW" | "REVIEW" | "ELEVATED" | "HIGH" | "BLOCKED";

export type GenomeStatus = "SEEDED" | "SIMULATED" | "DEFENDED" | "EVADING";

export type GenomeTarget = "RAIL" | "MESH";

export interface RoundMetrics {
  run_id: string;
  round_id: number;
  timestamp: string;
  detector_version: string;
  genome_version: number;
  pr_auc: number;
  recall_at_1pct_fpr: number;
  recall_at_0p1pct_fpr: number;
  per_class_recall: Record<string, number>;
  fpr_actual: number;
  ece: number | null;
  p50_latency_ms: number;
  p99_latency_ms: number;
  evasion_rate: number;
  surviving_variants: number;
  fidelity_pass_rate: number;
  focus_next: string[];
  agent_mode: Record<string, string>;
  notes: string;
}

export interface RunMeta {
  run_id: string;
  git_sha: string;
  config_hash: string;
  seed: number;
  n_rounds: number;
  dataset_rows: number;
  agent_modes: Record<string, string>;
  created_at: string;
}

export interface ReasonCode {
  feature_label: string;
  contribution: number;
  value_text: string;
}

export interface ScoreVerdict {
  txn_id: string;
  timestamp: string;
  rail: string;
  channel: string;
  amount: number;
  payer_vpa_hash: string;
  payee_vpa_hash: string;
  attack_class: string;
  risk_score: number;
  band: Band;
  flagged: boolean;
  reason_codes: ReasonCode[];
  latency_ms: number;
  round_id: number;
  model_version: string;
}

export interface RecallPoint {
  round_id: number;
  recall_at_fpr: number;
  fpr: number;
}

export interface SignatureShift {
  field: string;
  direction: string;
  magnitude: number | string;
  note: string;
}

export interface AttackVector {
  vector_id: string;
  name: string;
  taxonomy_ref: string;
  rail: string;
  channel: string;
  amplifier: string | null;
  target: GenomeTarget;
  signature: Record<string, SignatureShift>;
  sim_params: Record<string, unknown>;
  status: GenomeStatus;
  current_recall: number | null;
  recall_history: RecallPoint[];
  novelty: number;
  plausibility: number;
  impact: number;
  rank: number;
}

export interface RunLog {
  meta: RunMeta;
  rounds: RoundMetrics[];
  genome: AttackVector[];
  verdicts: ScoreVerdict[];
}

/** Plotly figure config — data + layout, asserted by chart tests. */
export interface PlotlyFigure {
  data: Record<string, unknown>[];
  layout: Record<string, unknown>;
  config?: Record<string, unknown>;
}

export const AGENT_ROSTER: readonly { id: string; label: string; squad: string }[] = [
  { id: "scout", label: "Scout", squad: "Identify" },
  { id: "grounder", label: "Grounder", squad: "Identify" },
  { id: "critic", label: "Critic", squad: "Identify" },
  { id: "scenario_architect", label: "Scenario Architect", squad: "Generate" },
  { id: "synthesist", label: "Synthesist", squad: "Generate" },
  { id: "fidelity_auditor", label: "Fidelity Auditor", squad: "Generate" },
  { id: "feature_smith", label: "Feature Smith", squad: "Defend" },
  { id: "trainer", label: "Trainer", squad: "Defend" },
  { id: "policy_explain", label: "Policy&Explain", squad: "Defend" },
  { id: "evasion_agent", label: "Evasion Agent", squad: "Arbitrate" },
  { id: "referee", label: "Referee", squad: "Arbitrate" },
] as const;

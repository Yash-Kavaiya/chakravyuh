import { describe, expect, it } from "vitest";
import { loopTrajectoryFigure, plotlyDarkLayout, recallSparkline, riskGaugeFigure, VIZ_COLORWAY } from "./charts";
import { TOKENS } from "./style";
import type { RoundMetrics } from "./types";

const rounds: RoundMetrics[] = [
  {
    run_id: "demo-loop",
    round_id: 0,
    timestamp: "2026-02-01T10:00:00Z",
    detector_version: "det_r000",
    genome_version: 1,
    pr_auc: 0.38,
    recall_at_1pct_fpr: 0.61,
    recall_at_0p1pct_fpr: 0.42,
    per_class_recall: {},
    fpr_actual: 0.01,
    ece: 0.06,
    p50_latency_ms: 1.8,
    p99_latency_ms: 6.2,
    evasion_rate: 0.61,
    surviving_variants: 23,
    fidelity_pass_rate: 1,
    focus_next: [],
    agent_mode: {},
    notes: "",
  },
  {
    run_id: "demo-loop",
    round_id: 1,
    timestamp: "2026-02-01T11:00:00Z",
    detector_version: "det_r001",
    genome_version: 2,
    pr_auc: 0.44,
    recall_at_1pct_fpr: 0.74,
    recall_at_0p1pct_fpr: 0.51,
    per_class_recall: {},
    fpr_actual: 0.01,
    ece: 0.04,
    p50_latency_ms: 1.6,
    p99_latency_ms: 4.8,
    evasion_rate: 0.45,
    surviving_variants: 14,
    fidelity_pass_rate: 1,
    focus_next: [],
    agent_mode: {},
    notes: "",
  },
];

describe("plotly helpers", () => {
  it("uses plotly_dark, transparent paper, and viz colorway", () => {
    const layout = plotlyDarkLayout();
    expect(layout.template).toBe("plotly_dark");
    expect(layout.paper_bgcolor).toBe("rgba(0,0,0,0)");
    expect(layout.plot_bgcolor).toBe("rgba(0,0,0,0)");
    expect(layout.colorway).toEqual([...VIZ_COLORWAY]);
    expect(VIZ_COLORWAY).toEqual(["#2D7FF9", "#7C5CFF", "#B45AFF", "#00A6A6", "#4A9EFF", "#5FD4D4"]);
  });

  it("risk gauge is gauge+number with six ramp steps", () => {
    const fig = riskGaugeFigure(94);
    expect(fig.data[0].type).toBe("indicator");
    expect(fig.data[0].mode).toBe("gauge+number");
    const steps = (fig.data[0].gauge as { steps: { range: number[] }[] }).steps;
    expect(steps).toHaveLength(6);
    expect(steps[0].range).toEqual([0, 20]);
    expect(steps[5].range).toEqual([90, 100]);
    expect(fig.layout.template).toBe("plotly_dark");
  });

  it("loop trajectory charts evasion, recall, survivors", () => {
    const fig = loopTrajectoryFigure(rounds);
    expect(fig.layout.template).toBe("plotly_dark");
    expect(fig.layout.colorway).toEqual([...VIZ_COLORWAY]);
    const names = fig.data.map((t) => t.name);
    expect(names).toEqual(["Evasion rate", "Recall @ 1% FPR", "Surviving variants"]);
    expect(fig.data[0].y).toEqual([0.61, 0.45]);
    expect(fig.data[1].y).toEqual([0.61, 0.74]);
    expect(fig.data[2].y).toEqual([23, 14]);
  });

  it("recall sparkline is a cool viz series", () => {
    const fig = recallSparkline([
      { round_id: 0, recall_at_fpr: 0.4, fpr: 0.01 },
      { round_id: 1, recall_at_fpr: 0.7, fpr: 0.01 },
    ]);
    expect(fig.layout.template).toBe("plotly_dark");
    expect((fig.data[0].line as { color: string }).color).toBe(TOKENS.viz4);
  });
});

/** Plotly helpers — plotly_dark + --viz-* colorway. No warm color except the risk gauge. */

import { TOKENS, VIZ_COLORWAY, riskHex, riskBand } from "./style";
import type { PlotlyFigure, RecallPoint, RoundMetrics } from "./types";

export { VIZ_COLORWAY };

export function plotlyDarkLayout(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    template: "plotly_dark",
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: {
      family: TOKENS.fontBody,
      color: TOKENS.textMid,
      size: 12,
    },
    colorway: [...VIZ_COLORWAY],
    margin: { t: 24, r: 16, b: 40, l: 48 },
    legend: {
      orientation: "h",
      y: 1.12,
      font: { color: TOKENS.textMid, size: 12 },
    },
    xaxis: {
      gridcolor: TOKENS.border,
      zerolinecolor: TOKENS.border,
      linecolor: TOKENS.borderStrong,
      tickfont: { color: TOKENS.textLo },
    },
    yaxis: {
      gridcolor: TOKENS.border,
      zerolinecolor: TOKENS.border,
      linecolor: TOKENS.borderStrong,
      tickfont: { color: TOKENS.textLo },
    },
    ...overrides,
  };
}

/** Risk gauge = Plotly Indicator gauge+number with steps at the six ramp stops. */
export function riskGaugeFigure(score: number): PlotlyFigure {
  const band = riskBand(score);
  return {
    data: [
      {
        type: "indicator",
        mode: "gauge+number",
        value: score,
        number: {
          font: { family: TOKENS.fontMono, color: TOKENS.textHi, size: 28 },
          suffix: `  ${band}`,
        },
        gauge: {
          axis: { range: [0, 100], tickcolor: TOKENS.textLo },
          bar: { color: riskHex(band) },
          bgcolor: "rgba(0,0,0,0)",
          bordercolor: TOKENS.border,
          steps: [
            { range: [0, 20], color: TOKENS.risk00 },
            { range: [20, 40], color: TOKENS.risk20 },
            { range: [40, 60], color: TOKENS.risk40 },
            { range: [60, 75], color: TOKENS.risk60 },
            { range: [75, 90], color: TOKENS.risk80 },
            { range: [90, 100], color: TOKENS.risk100 },
          ],
        },
      },
    ],
    layout: plotlyDarkLayout({
      margin: { t: 32, r: 24, b: 16, l: 24 },
      height: 220,
    }),
    config: { displayModeBar: false, responsive: true },
  };
}

/** Money-shot: evasion_rate, recall_at_1pct_fpr, surviving_variants across rounds. */
export function loopTrajectoryFigure(rounds: RoundMetrics[]): PlotlyFigure {
  const x = rounds.map((r) => r.round_id);
  return {
    data: [
      {
        type: "scatter",
        mode: "lines+markers",
        name: "Evasion rate",
        x,
        y: rounds.map((r) => r.evasion_rate),
        line: { color: VIZ_COLORWAY[0], width: 2 },
        marker: { size: 8 },
        hovertemplate: "round %{x}<br>evasion %{y:.1%}<extra></extra>",
      },
      {
        type: "scatter",
        mode: "lines+markers",
        name: "Recall @ 1% FPR",
        x,
        y: rounds.map((r) => r.recall_at_1pct_fpr),
        line: { color: VIZ_COLORWAY[3], width: 2 },
        marker: { size: 8 },
        hovertemplate: "round %{x}<br>recall %{y:.1%}<extra></extra>",
      },
      {
        type: "scatter",
        mode: "lines+markers",
        name: "Surviving variants",
        x,
        y: rounds.map((r) => r.surviving_variants),
        yaxis: "y2",
        line: { color: VIZ_COLORWAY[1], width: 2, dash: "dot" },
        marker: { size: 8 },
        hovertemplate: "round %{x}<br>survivors %{y}<extra></extra>",
      },
    ],
    layout: plotlyDarkLayout({
      height: 340,
      yaxis: {
        title: { text: "Rate", font: { color: TOKENS.textLo } },
        range: [0, 1],
        gridcolor: TOKENS.border,
        tickformat: ".0%",
        tickfont: { color: TOKENS.textLo },
      },
      yaxis2: {
        title: { text: "Survivors", font: { color: TOKENS.textLo } },
        overlaying: "y",
        side: "right",
        rangemode: "tozero",
        gridcolor: "rgba(0,0,0,0)",
        tickfont: { color: TOKENS.textLo },
      },
      xaxis: {
        title: { text: "Round", font: { color: TOKENS.textLo } },
        dtick: 1,
        gridcolor: TOKENS.border,
        tickfont: { color: TOKENS.textLo },
      },
    }),
    config: { displayModeBar: false, responsive: true },
  };
}

export function recallSparkline(history: RecallPoint[]): PlotlyFigure {
  const x = history.map((p) => p.round_id);
  const y = history.map((p) => p.recall_at_fpr);
  return {
    data: [
      {
        type: "scatter",
        mode: "lines+markers",
        x,
        y,
        line: { color: VIZ_COLORWAY[3], width: 2 },
        marker: { size: 6, color: VIZ_COLORWAY[3] },
        hovertemplate: "round %{x}<br>recall %{y:.1%}<extra></extra>",
      },
    ],
    layout: plotlyDarkLayout({
      height: 120,
      margin: { t: 8, r: 8, b: 24, l: 36 },
      showlegend: false,
      xaxis: { dtick: 1, gridcolor: TOKENS.border, tickfont: { color: TOKENS.textLo, size: 10 } },
      yaxis: {
        range: [0, 1],
        tickformat: ".0%",
        gridcolor: TOKENS.border,
        tickfont: { color: TOKENS.textLo, size: 10 },
      },
    }),
    config: { displayModeBar: false, staticPlot: false, responsive: true },
  };
}

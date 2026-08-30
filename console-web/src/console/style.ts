/** Design tokens from docs/style.md §2–§4, plus riskBand matching band_for. */

import type { Band } from "./types";

export type { Band };

/** Hex values live only here. Components consume CSS variables. */
export const TOKENS = {
  mcRed: "#EB001B",
  mcOrange: "#FF5F00",
  mcYellow: "#F79E1B",
  mcRed400: "#FF4D5E",
  mcOrange400: "#FF8A3D",

  risk00: "#4A5568",
  risk20: "#7C8598",
  risk40: "#F79E1B",
  risk60: "#FF8A3D",
  risk80: "#FF5F00",
  risk100: "#EB001B",
  riskGradient: "linear-gradient(90deg, #4A5568 0%, #F79E1B 45%, #FF5F00 72%, #EB001B 100%)",

  surface0: "#10131A",
  surface1: "#171B24",
  surface2: "#1F2430",
  surface3: "#2A3040",
  border: "#252B37",
  borderStrong: "#363E4F",

  textHi: "#F2F4F8",
  textMid: "#A8B0C0",
  textLo: "#6B7383",
  textInv: "#10131A",

  accent: "#2D7FF9",
  accentSoft: "#1B3A63",
  cleared: "#00A6A6",
  agentActive: "#7C5CFF",
  agentIdle: "#4A5568",

  viz1: "#2D7FF9",
  viz2: "#7C5CFF",
  viz3: "#B45AFF",
  viz4: "#00A6A6",
  viz5: "#4A9EFF",
  viz6: "#5FD4D4",

  fontDisplay: '"MarkPro", "Mark Pro", "Manrope", "Plus Jakarta Sans", system-ui, sans-serif',
  fontBody: '"MarkPro", "Mark Pro", "Inter", system-ui, sans-serif',
  fontMono: '"JetBrains Mono", "IBM Plex Mono", "SF Mono", ui-monospace, monospace',

  tDisplay: "40px/44px",
  tH1: "28px/34px",
  tH2: "20px/26px",
  tH3: "16px/22px",
  tBody: "14px/20px",
  tSm: "13px/18px",
  tXs: "11px/16px",
  tEyebrow: "11px/16px",
  tMono: "13px/18px",
  tMonoLg: "18px/24px",

  rSm: "4px",
  rMd: "8px",
  rLg: "12px",
  rFull: "999px",

  s1: "4px",
  s2: "8px",
  s3: "12px",
  s4: "16px",
  s5: "20px",
  s6: "24px",
  s8: "32px",
  s12: "48px",

  ease: "cubic-bezier(0.2, 0, 0.2, 1)",
  durFast: "120ms",
  durBase: "200ms",
  durSlow: "400ms",
} as const;

/** style.md §2.2 stops — identical to band_for in service/contracts.py */
const BAND_STOPS: readonly { min: number; band: Band; token: keyof typeof TOKENS; cssVar: string }[] = [
  { min: 90, band: "BLOCKED", token: "risk100", cssVar: "--risk-100" },
  { min: 75, band: "HIGH", token: "risk80", cssVar: "--risk-80" },
  { min: 60, band: "ELEVATED", token: "risk60", cssVar: "--risk-60" },
  { min: 40, band: "REVIEW", token: "risk40", cssVar: "--risk-40" },
  { min: 20, band: "LOW", token: "risk20", cssVar: "--risk-20" },
  { min: 0, band: "CLEARED", token: "risk00", cssVar: "--risk-00" },
];

export function riskBand(score: number): Band {
  const clipped = Math.max(0, Math.min(100, Math.trunc(score)));
  for (const stop of BAND_STOPS) {
    if (clipped >= stop.min) return stop.band;
  }
  return "CLEARED";
}

export function riskCssVar(band: Band): string {
  return BAND_STOPS.find((s) => s.band === band)?.cssVar ?? "--risk-00";
}

export function riskHex(band: Band): string {
  const stop = BAND_STOPS.find((s) => s.band === band);
  return stop ? TOKENS[stop.token] : TOKENS.risk00;
}

/** Gauge / heatmap interpolation across the six ramp stops. */
export function riskRampHex(score: number): string {
  const stops = [
    { at: 0, hex: TOKENS.risk00 },
    { at: 20, hex: TOKENS.risk20 },
    { at: 40, hex: TOKENS.risk40 },
    { at: 60, hex: TOKENS.risk60 },
    { at: 75, hex: TOKENS.risk80 },
    { at: 90, hex: TOKENS.risk100 },
    { at: 100, hex: TOKENS.risk100 },
  ];
  const s = Math.max(0, Math.min(100, score));
  for (let i = 0; i < stops.length - 1; i += 1) {
    const a = stops[i];
    const b = stops[i + 1];
    if (s >= a.at && s <= b.at) {
      const t = (s - a.at) / (b.at - a.at || 1);
      return lerpHex(a.hex, b.hex, t);
    }
  }
  return TOKENS.risk100;
}

function lerpHex(a: string, b: string, t: number): string {
  const pa = hexToRgb(a);
  const pb = hexToRgb(b);
  const r = Math.round(pa[0] + (pb[0] - pa[0]) * t);
  const g = Math.round(pa[1] + (pb[1] - pa[1]) * t);
  const bl = Math.round(pa[2] + (pb[2] - pa[2]) * t);
  return `#${[r, g, bl].map((n) => n.toString(16).padStart(2, "0")).join("")}`;
}

function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "");
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

export const VIZ_COLORWAY = [
  TOKENS.viz1,
  TOKENS.viz2,
  TOKENS.viz3,
  TOKENS.viz4,
  TOKENS.viz5,
  TOKENS.viz6,
] as const;

/** style.md §2.7 — optional light surfaces/text. Risk ramp stays warm. */
export const LIGHT_TOKENS = {
  surface0: "#FFFFFF",
  surface1: "#F7F8FA",
  surface2: "#EDEFF3",
  surface3: "#E1E4EA",
  border: "#E1E4EA",
  borderStrong: "#C5CAD3",
  textHi: "#10131A",
  textMid: "#4A5262",
  textLo: "#7C8598",
  textInv: "#10131A",
  accentSoft: "#DCE8FA",
} as const;

export const LIGHT_CSS_VARIABLES: string = `[data-theme="light"] {
  --surface-0: ${LIGHT_TOKENS.surface0};
  --surface-1: ${LIGHT_TOKENS.surface1};
  --surface-2: ${LIGHT_TOKENS.surface2};
  --surface-3: ${LIGHT_TOKENS.surface3};
  --border: ${LIGHT_TOKENS.border};
  --border-strong: ${LIGHT_TOKENS.borderStrong};
  --text-hi: ${LIGHT_TOKENS.textHi};
  --text-mid: ${LIGHT_TOKENS.textMid};
  --text-lo: ${LIGHT_TOKENS.textLo};
  --text-inv: ${LIGHT_TOKENS.textInv};
  --accent-soft: ${LIGHT_TOKENS.accentSoft};
}`;

export const CSS_VARIABLES: string = `:root {
  --mc-red: ${TOKENS.mcRed};
  --mc-orange: ${TOKENS.mcOrange};
  --mc-yellow: ${TOKENS.mcYellow};
  --mc-red-400: ${TOKENS.mcRed400};
  --mc-orange-400: ${TOKENS.mcOrange400};
  --risk-00: ${TOKENS.risk00};
  --risk-20: ${TOKENS.risk20};
  --risk-40: ${TOKENS.risk40};
  --risk-60: ${TOKENS.risk60};
  --risk-80: ${TOKENS.risk80};
  --risk-100: ${TOKENS.risk100};
  --risk-gradient: ${TOKENS.riskGradient};
  --surface-0: ${TOKENS.surface0};
  --surface-1: ${TOKENS.surface1};
  --surface-2: ${TOKENS.surface2};
  --surface-3: ${TOKENS.surface3};
  --border: ${TOKENS.border};
  --border-strong: ${TOKENS.borderStrong};
  --text-hi: ${TOKENS.textHi};
  --text-mid: ${TOKENS.textMid};
  --text-lo: ${TOKENS.textLo};
  --text-inv: ${TOKENS.textInv};
  --accent: ${TOKENS.accent};
  --accent-soft: ${TOKENS.accentSoft};
  --cleared: ${TOKENS.cleared};
  --agent-active: ${TOKENS.agentActive};
  --agent-idle: ${TOKENS.agentIdle};
  --viz-1: ${TOKENS.viz1};
  --viz-2: ${TOKENS.viz2};
  --viz-3: ${TOKENS.viz3};
  --viz-4: ${TOKENS.viz4};
  --viz-5: ${TOKENS.viz5};
  --viz-6: ${TOKENS.viz6};
  --font-display: ${TOKENS.fontDisplay};
  --font-body: ${TOKENS.fontBody};
  --font-mono: ${TOKENS.fontMono};
  --t-display-size: 40px; --t-display-lh: 44px; --t-display-w: 700;
  --t-h1-size: 28px; --t-h1-lh: 34px; --t-h1-w: 700;
  --t-h2-size: 20px; --t-h2-lh: 26px; --t-h2-w: 600;
  --t-h3-size: 16px; --t-h3-lh: 22px; --t-h3-w: 600;
  --t-body-size: 14px; --t-body-lh: 20px; --t-body-w: 400;
  --t-sm-size: 13px; --t-sm-lh: 18px; --t-sm-w: 400;
  --t-xs-size: 11px; --t-xs-lh: 16px; --t-xs-w: 500;
  --t-eyebrow-size: 11px; --t-eyebrow-lh: 16px; --t-eyebrow-w: 600; --t-eyebrow-ls: 0.08em;
  --t-mono-size: 13px; --t-mono-lh: 18px;
  --t-mono-lg-size: 18px; --t-mono-lg-lh: 24px;
  --r-sm: ${TOKENS.rSm};
  --r-md: ${TOKENS.rMd};
  --r-lg: ${TOKENS.rLg};
  --r-full: ${TOKENS.rFull};
  --s-1: ${TOKENS.s1}; --s-2: ${TOKENS.s2}; --s-3: ${TOKENS.s3}; --s-4: ${TOKENS.s4};
  --s-5: ${TOKENS.s5}; --s-6: ${TOKENS.s6}; --s-8: ${TOKENS.s8}; --s-12: ${TOKENS.s12};
  --ease: ${TOKENS.ease};
  --dur-fast: ${TOKENS.durFast};
  --dur-base: ${TOKENS.durBase};
  --dur-slow: ${TOKENS.durSlow};
}

${LIGHT_CSS_VARIABLES}`;

const STYLE_TAG_ID = "chakra-tokens";

export function injectStyle(doc: Document = document): void {
  let tag = doc.getElementById(STYLE_TAG_ID) as HTMLStyleElement | null;
  if (!tag) {
    tag = doc.createElement("style");
    tag.id = STYLE_TAG_ID;
    doc.head.appendChild(tag);
  }
  tag.textContent = CSS_VARIABLES;
}

export const BANDS: readonly Band[] = ["CLEARED", "LOW", "REVIEW", "ELEVATED", "HIGH", "BLOCKED"];

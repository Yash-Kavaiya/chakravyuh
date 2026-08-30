import { describe, expect, it } from "vitest";
import { CSS_VARIABLES, injectStyle, LIGHT_CSS_VARIABLES, riskBand, TOKENS } from "./style";

const STOPS: [number, ReturnType<typeof riskBand>][] = [
  [0, "CLEARED"],
  [19, "CLEARED"],
  [20, "LOW"],
  [39, "LOW"],
  [40, "REVIEW"],
  [59, "REVIEW"],
  [60, "ELEVATED"],
  [74, "ELEVATED"],
  [75, "HIGH"],
  [89, "HIGH"],
  [90, "BLOCKED"],
  [100, "BLOCKED"],
];

describe("riskBand", () => {
  it.each(STOPS)("score %i → %s", (score, band) => {
    expect(riskBand(score)).toBe(band);
  });

  it("clips below 0 and above 100", () => {
    expect(riskBand(-5)).toBe("CLEARED");
    expect(riskBand(150)).toBe("BLOCKED");
  });

  it("truncates fractional scores like an int 0–100", () => {
    expect(riskBand(19.9)).toBe("CLEARED");
    expect(riskBand(20.1)).toBe("LOW");
  });
});

describe("tokens", () => {
  it("exports the full token set used by CSS variables", () => {
    expect(TOKENS.cleared).toBe("#00A6A6");
    expect(TOKENS.accent).toBe("#2D7FF9");
    expect(TOKENS.risk100).toBe("#EB001B");
    expect(TOKENS.surface0).toBe("#10131A");
    expect(CSS_VARIABLES).toContain("--cleared:");
    expect(CSS_VARIABLES).toContain("--risk-00:");
    expect(CSS_VARIABLES).toContain("--viz-1:");
    expect(CSS_VARIABLES).toContain("--font-mono:");
    expect(CSS_VARIABLES).toContain("--r-full:");
    expect(CSS_VARIABLES).toContain("--dur-slow:");
  });

  it("injectStyle writes the token stylesheet", () => {
    injectStyle(document);
    const tag = document.getElementById("chakra-tokens");
    expect(tag?.textContent).toContain("--accent:");
  });
});

describe("light theme tokens", () => {
  it("includes style.md §2.7 surfaces and text", () => {
    expect(LIGHT_CSS_VARIABLES).toContain("--surface-0: #FFFFFF");
    expect(LIGHT_CSS_VARIABLES).toContain("--text-hi: #10131A");
    expect(LIGHT_CSS_VARIABLES).toContain("--surface-1: #F7F8FA");
    expect(LIGHT_CSS_VARIABLES).toContain("--text-mid: #4A5262");
    expect(LIGHT_CSS_VARIABLES).toContain("--text-lo: #7C8598");
    expect(LIGHT_CSS_VARIABLES).toContain("--border: #E1E4EA");
    expect(CSS_VARIABLES).toContain(LIGHT_CSS_VARIABLES);
  });

  it("does not recolor the risk ramp — warm still means risk", () => {
    expect(LIGHT_CSS_VARIABLES).not.toContain("--risk-100:");
    expect(LIGHT_CSS_VARIABLES).not.toContain("--mc-red:");
  });
});

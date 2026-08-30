import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { parseMetricsJsonl, parseRunLog } from "./dataAccess";

const here = dirname(fileURLToPath(import.meta.url));
const fixtureDir = resolve(here, "../../public/fixtures");

function read(name: string): string {
  return readFileSync(resolve(fixtureDir, name), "utf8");
}

describe("dataAccess", () => {
  it("parses RoundMetrics jsonl (3 rounds, money-shot trajectory)", () => {
    const rounds = parseMetricsJsonl(read("demo.jsonl"));
    expect(rounds).toHaveLength(3);
    expect(rounds[0].run_id).toBe("demo-loop");
    expect(rounds[0].evasion_rate).toBe(0.61);
    expect(rounds[2].recall_at_1pct_fpr).toBe(0.84);
    expect(rounds[2].surviving_variants).toBe(7);
    expect(rounds[2].p99_latency_ms).toBe(4.1);
    expect(rounds[0].evasion_rate).toBeGreaterThan(rounds[2].evasion_rate);
    expect(rounds[2].recall_at_1pct_fpr).toBeGreaterThan(rounds[0].recall_at_1pct_fpr);
  });

  it("parses combined run.json genome + verdicts", () => {
    const log = parseRunLog(JSON.parse(read("run.json")));
    expect(log.meta.run_id).toBe("demo-loop");
    expect(log.genome.length).toBeGreaterThanOrEqual(8);
    expect(log.genome.some((v) => v.status === "EVADING")).toBe(true);
    expect(log.genome.some((v) => v.status === "SEEDED")).toBe(true);
    expect(log.verdicts.length).toBe(20);
    const blocked = log.verdicts.find((v) => v.band === "BLOCKED");
    expect(blocked).toBeDefined();
    expect(blocked!.reason_codes[0].feature_label).not.toMatch(/_/);
    expect(blocked!.reason_codes[0].feature_label.toLowerCase()).not.toContain("beneficiary_fanin");
  });
});

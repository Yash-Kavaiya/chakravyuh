import { riskBand, riskCssVar } from "../console/style";
import type { Band } from "../console/types";

export function RiskBadge({ score, band }: { score: number; band?: Band }) {
  const resolved = band ?? riskBand(score);
  const cssVar = riskCssVar(resolved);
  return (
    <span
      className="risk-badge"
      style={{ ["--risk" as string]: `var(${cssVar})` }}
      data-testid="risk-badge"
      data-band={resolved}
    >
      <span className="mono">{String(score).padStart(2, "0")}</span>
      <span>{resolved}</span>
    </span>
  );
}

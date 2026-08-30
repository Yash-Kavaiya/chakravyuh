import { useState } from "react";
import { riskCssVar } from "../console/style";
import type { ScoreVerdict } from "../console/types";
import { RiskBadge } from "./RiskBadge";

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN")}`;
}

function clock(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toISOString().slice(11, 19);
}

export function VerdictRow({
  verdict,
  expandable = false,
}: {
  verdict: ScoreVerdict;
  expandable?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const cssVar = riskCssVar(verdict.band);
  return (
    <article
      className="verdict-row"
      style={{ ["--risk" as string]: `var(${cssVar})` }}
      data-testid="verdict-row"
      data-band={verdict.band}
      data-txn={verdict.txn_id}
    >
      <button
        type="button"
        className="verdict-row__main"
        aria-expanded={expandable ? open : undefined}
        onClick={expandable ? () => setOpen((v) => !v) : undefined}
        disabled={!expandable}
      >
        <span className="mono verdict-row__ts">{clock(verdict.timestamp)}</span>
        <span className="eyebrow verdict-row__rail">
          {verdict.rail}·{verdict.channel}
        </span>
        <span className="mono verdict-row__amt">{formatInr(verdict.amount)}</span>
        <span className="mono verdict-row__id">vpa:{verdict.payer_vpa_hash.slice(0, 4)}…</span>
        <RiskBadge score={verdict.risk_score} band={verdict.band} />
        {expandable ? <span className="verdict-row__chev">{open ? "▾" : "▸"}</span> : null}
      </button>
      {expandable && open ? (
        <ul className="shap-list" data-testid="shap-panel">
          {verdict.reason_codes.map((code) => {
            const pos = code.contribution >= 0;
            const width = Math.min(100, Math.abs(code.contribution) * 180);
            return (
              <li key={code.feature_label} className="shap-item">
                <span className="shap-label">{code.feature_label}</span>
                <span
                  className="shap-bar"
                  style={{
                    width: `${width}%`,
                    background: pos ? `var(${cssVar})` : "var(--cleared)",
                  }}
                />
                <span className="mono shap-val">{code.contribution.toFixed(2)}</span>
              </li>
            );
          })}
        </ul>
      ) : null}
    </article>
  );
}

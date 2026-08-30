import { useMemo, useState } from "react";
import { recallSparkline } from "../console/charts";
import { GenomeCard } from "../components/GenomeCard";
import { PlotPanel } from "../components/PlotPanel";
import { useRunLog } from "../components/RunContext";

const RAILS = ["ALL", "UPI", "IMPS", "NEFT", "RTGS", "CARD", "AEPS"] as const;
const STATUSES = ["ALL", "SEEDED", "SIMULATED", "DEFENDED", "EVADING"] as const;

export function GenomeBrowser() {
  const log = useRunLog();
  const [rail, setRail] = useState<(typeof RAILS)[number]>("ALL");
  const [status, setStatus] = useState<(typeof STATUSES)[number]>("ALL");
  const [selectedId, setSelectedId] = useState(log.genome[0]?.vector_id ?? "");

  const filtered = useMemo(
    () =>
      log.genome.filter((v) => (rail === "ALL" || v.rail === rail) && (status === "ALL" || v.status === status)),
    [log.genome, rail, status],
  );

  const selected = filtered.find((v) => v.vector_id === selectedId) ?? filtered[0] ?? null;

  return (
    <section className="screen genome-screen" data-testid="screen-genome">
      <p className="eyebrow screen-kicker">Recon · Identify</p>
      <h1 className="screen-title">Attack genome</h1>
      <div className="filter-bar">
        <label>
          <span className="eyebrow">Rail</span>
          <select value={rail} onChange={(e) => setRail(e.target.value as (typeof RAILS)[number])} data-testid="filter-rail">
            {RAILS.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="eyebrow">Status</span>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as (typeof STATUSES)[number])}
            data-testid="filter-status"
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="genome-layout">
        <aside className="genome-rail" data-testid="genome-rail">
          {filtered.map((v) => (
            <GenomeCard
              key={v.vector_id}
              vector={v}
              selected={selected?.vector_id === v.vector_id}
              onSelect={setSelectedId}
            />
          ))}
        </aside>
        <div className="panel genome-detail" data-testid="genome-detail">
          {selected ? (
            <>
              <header className="genome-detail__head">
                <span className="mono">{selected.vector_id}</span>
                <h2>{selected.name}</h2>
                <p className="muted">
                  {selected.taxonomy_ref} · {selected.target} · amp {selected.amplifier ?? "none"}
                </p>
              </header>
              <p className="eyebrow">Signature</p>
              <ul className="sig-list">
                {Object.entries(selected.signature).map(([key, shift]) => (
                  <li key={key}>
                    <span className="sig-note">{shift.note}</span>
                    <span className="muted">
                      {shift.direction} {String(shift.magnitude)}
                    </span>
                  </li>
                ))}
                {Object.keys(selected.signature).length === 0 ? <li className="muted">Mesh vector — no rail signature.</li> : null}
              </ul>
              <p className="eyebrow">Recall sparkline</p>
              {selected.recall_history.length > 0 ? (
                <PlotPanel figure={recallSparkline(selected.recall_history)} testId="recall-sparkline" className="sparkline" />
              ) : (
                <p className="muted" data-testid="recall-sparkline">
                  No recall history yet (still {selected.status.toLowerCase()}).
                </p>
              )}
            </>
          ) : (
            <p className="muted">No vectors match the current filters.</p>
          )}
        </div>
      </div>
    </section>
  );
}

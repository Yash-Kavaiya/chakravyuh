import { useEffect, useState } from "react";
import { useRunLog } from "../components/RunContext";
import { VerdictRow } from "../components/VerdictRow";

const RATES = [
  { label: "0.5×", ms: 800 },
  { label: "1×", ms: 400 },
  { label: "2×", ms: 200 },
] as const;

export function SimStream({ autoPlay = true }: { autoPlay?: boolean }) {
  const log = useRunLog();
  const [paused, setPaused] = useState(!autoPlay);
  const [rateIx, setRateIx] = useState(1);
  const [visible, setVisible] = useState(autoPlay ? 0 : log.verdicts.length);
  const [klass, setKlass] = useState("ALL");

  const classes = ["ALL", ...Array.from(new Set(log.verdicts.map((v) => v.attack_class)))];

  useEffect(() => {
    if (paused) return;
    const id = window.setInterval(() => {
      setVisible((n) => Math.min(log.verdicts.length, n + 1));
    }, RATES[rateIx].ms);
    return () => window.clearInterval(id);
  }, [paused, rateIx, log.verdicts.length]);

  const rows = log.verdicts.slice(0, visible).filter((v) => klass === "ALL" || v.attack_class === klass);

  return (
    <section className="screen" data-testid="screen-sim">
      <header className="sim-head">
        <div>
          <p className="eyebrow screen-kicker">Red cell · Generate</p>
          <h1 className="screen-title">Simulation stream</h1>
        </div>
        <div className="sim-controls">
          <label>
            <span className="eyebrow">Class</span>
            <select value={klass} onChange={(e) => setKlass(e.target.value)} data-testid="sim-class">
              {classes.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="eyebrow">Rate</span>
            <select value={rateIx} onChange={(e) => setRateIx(Number(e.target.value))} data-testid="sim-rate">
              {RATES.map((r, i) => (
                <option key={r.label} value={i}>
                  {r.label}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn-secondary" onClick={() => setPaused((p) => !p)} data-testid="sim-pause">
            {paused ? "Play" : "Pause"}
          </button>
        </div>
      </header>
      <div className="verdict-list sim-list">
        {[...rows].reverse().map((v) => (
          <VerdictRow key={v.txn_id} verdict={v} />
        ))}
      </div>
    </section>
  );
}

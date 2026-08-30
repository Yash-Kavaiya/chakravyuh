import { useRunLog } from "../components/RunContext";
import { VerdictRow } from "../components/VerdictRow";

export function VerdictFeed() {
  const log = useRunLog();
  const last = log.rounds[log.rounds.length - 1];
  const volume = log.verdicts.length;
  const blocked = log.verdicts.filter((v) => v.flagged).length;
  const blockRate = volume ? blocked / volume : 0;
  return (
    <section className="screen" data-testid="screen-verdicts">
      <p className="eyebrow screen-kicker">Blue cell · Defend</p>
      <h1 className="screen-title">Verdict feed</h1>
      <div className="kpi-strip" data-testid="kpi-strip">
        <div className="kpi">
          <p className="eyebrow">Volume scored</p>
          <p className="mono kpi-value">{volume}</p>
        </div>
        <div className="kpi">
          <p className="eyebrow">Block rate</p>
          <p className="mono kpi-value">{Math.round(blockRate * 100)}%</p>
        </div>
        <div className="kpi">
          <p className="eyebrow">FPR</p>
          <p className="mono kpi-value">{(last.fpr_actual * 100).toFixed(1)}%</p>
        </div>
        <div className="kpi kpi-emphasis">
          <p className="eyebrow">p99 latency</p>
          <p className="mono kpi-value" data-testid="p99-latency">
            {last.p99_latency_ms.toFixed(1)} ms
          </p>
        </div>
      </div>
      <div className="verdict-list">
        {log.verdicts.map((v) => (
          <VerdictRow key={v.txn_id} verdict={v} expandable />
        ))}
      </div>
    </section>
  );
}

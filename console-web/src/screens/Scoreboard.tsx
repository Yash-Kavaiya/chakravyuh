import { loopTrajectoryFigure } from "../console/charts";
import { AgentMesh } from "../components/AgentMesh";
import { PlotPanel } from "../components/PlotPanel";
import { useRunLog } from "../components/RunContext";

function pct(n: number): string {
  return `${Math.round(n * 100)}%`;
}

function Hero({
  label,
  value,
  previous,
  goodWhenDown,
}: {
  label: string;
  value: string;
  previous: string;
  goodWhenDown: boolean;
}) {
  const currN = Number(value.replace(/[^\d.-]/g, ""));
  const prevN = Number(previous.replace(/[^\d.-]/g, ""));
  const falling = currN < prevN;
  const rising = currN > prevN;
  const good = goodWhenDown ? falling : rising;
  const arrow = falling ? "↓" : rising ? "↑" : "→";
  return (
    <div className="hero-metric" data-testid={`hero-${label}`}>
      <p className="eyebrow">{label}</p>
      <p className="hero-value mono">
        {value}
        <span className={good ? "delta-good" : "delta-neutral"} aria-hidden="true">
          {arrow}
        </span>
      </p>
      <p className="hero-was">was {previous}</p>
    </div>
  );
}

export function Scoreboard() {
  const log = useRunLog();
  const first = log.rounds[0];
  const last = log.rounds[log.rounds.length - 1];
  const figure = loopTrajectoryFigure(log.rounds);
  return (
    <section className="screen screen-scoreboard" data-testid="screen-scoreboard">
      <p className="eyebrow screen-kicker">Arbiter · Closed loop</p>
      <h1 className="screen-title">Loop scoreboard</h1>
      <div className="hero-row">
        <Hero
          label="EVASION RATE"
          value={pct(last.evasion_rate)}
          previous={pct(first.evasion_rate)}
          goodWhenDown
        />
        <Hero
          label="RECALL @ 1% FPR"
          value={pct(last.recall_at_1pct_fpr)}
          previous={pct(first.recall_at_1pct_fpr)}
          goodWhenDown={false}
        />
        <Hero
          label="SURVIVING VARIANTS"
          value={String(last.surviving_variants)}
          previous={String(first.surviving_variants)}
          goodWhenDown
        />
      </div>
      <div className="gradient-moment" aria-hidden="true" />
      <div className="panel scoreboard-chart">
        <p className="eyebrow">Trajectory</p>
        <PlotPanel figure={figure} testId="loop-chart" className="chart-frame" />
      </div>
      <div className="panel">
        <p className="eyebrow">Agent mesh</p>
        <p className="panel-copy">Eleven roles, four squads. Replay of a completed run — all nodes cleared.</p>
        <AgentMesh completed />
      </div>
    </section>
  );
}

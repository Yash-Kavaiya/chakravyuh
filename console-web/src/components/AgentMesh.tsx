import { AGENT_ROSTER } from "../console/types";

const POS: Record<string, { x: number; y: number }> = {
  scout: { x: 70, y: 48 },
  grounder: { x: 160, y: 48 },
  critic: { x: 250, y: 48 },
  scenario_architect: { x: 70, y: 140 },
  synthesist: { x: 160, y: 140 },
  fidelity_auditor: { x: 250, y: 140 },
  feature_smith: { x: 70, y: 232 },
  trainer: { x: 160, y: 232 },
  policy_explain: { x: 250, y: 232 },
  evasion_agent: { x: 115, y: 324 },
  referee: { x: 205, y: 324 },
};

const EDGES: [string, string][] = [
  ["scout", "grounder"],
  ["grounder", "critic"],
  ["critic", "scenario_architect"],
  ["scenario_architect", "synthesist"],
  ["synthesist", "fidelity_auditor"],
  ["fidelity_auditor", "feature_smith"],
  ["feature_smith", "trainer"],
  ["trainer", "policy_explain"],
  ["policy_explain", "evasion_agent"],
  ["evasion_agent", "referee"],
];

export function AgentMesh({
  completed = true,
  activeId,
}: {
  completed?: boolean;
  activeId?: string;
}) {
  return (
    <svg
      className="agent-mesh"
      viewBox="0 0 320 380"
      role="img"
      aria-label="Eleven-agent mesh: Identify, Generate, Defend, Arbitrate"
      data-testid="agent-mesh"
    >
      {EDGES.map(([a, b]) => (
        <line
          key={`${a}-${b}`}
          x1={POS[a].x}
          y1={POS[a].y}
          x2={POS[b].x}
          y2={POS[b].y}
          className="agent-edge"
        />
      ))}
      {AGENT_ROSTER.map((agent) => {
        const p = POS[agent.id];
        const active = activeId === agent.id;
        const done = completed && !active;
        return (
          <g key={agent.id} transform={`translate(${p.x}, ${p.y})`} data-agent={agent.id}>
            <circle
              r="20"
              className={`agent-node${active ? " is-active" : ""}${done ? " is-done" : ""}`}
            />
            <text y="36" textAnchor="middle" className="agent-label">
              {agent.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

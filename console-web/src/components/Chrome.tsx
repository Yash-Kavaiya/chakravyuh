import { NavLink, Outlet } from "react-router-dom";
import { BANDS } from "../console/style";
import { useRunLog } from "./RunContext";

const NAV = [
  { to: "/", label: "Scoreboard", end: true },
  { to: "/verdicts", label: "Verdicts" },
  { to: "/genome", label: "Genome" },
  { to: "/sim", label: "Sim stream" },
];

export function Chrome() {
  const log = useRunLog();
  return (
    <div className="app-shell">
      <header className="chrome">
        <div className="brand">
          <svg className="mark" viewBox="0 0 32 32" aria-hidden="true">
            <circle cx="12" cy="16" r="9" className="mark-a" />
            <circle cx="20" cy="16" r="9" className="mark-b" />
          </svg>
          <div>
            <p className="eyebrow">Chakra Console</p>
            <p className="brand-sub">Closed-loop adversarial lab</p>
          </div>
        </div>
        <nav className="chrome-nav" aria-label="Primary">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-link${isActive ? " is-active" : ""}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="chrome-meta">
          <span className="eyebrow">Run</span>
          <span className="mono" data-testid="run-id">
            {log.meta.run_id}
          </span>
        </div>
      </header>
      <div className="legend" aria-label="Risk legend">
        {BANDS.map((band) => (
          <span key={band} className="legend-item">
            <i className={`legend-swatch band-${band.toLowerCase()}`} />
            {band}
          </span>
        ))}
      </div>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}

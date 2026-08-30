import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { BANDS } from "../console/style";
import { useRunLog } from "./RunContext";

const NAV = [
  { to: "/", label: "Scoreboard", end: true },
  { to: "/verdicts", label: "Verdicts" },
  { to: "/genome", label: "Genome" },
  { to: "/sim", label: "Sim stream" },
];

type Theme = "dark" | "light";

export function Chrome() {
  const log = useRunLog();
  const [theme, setTheme] = useState<Theme>("dark");

  useEffect(() => {
    const rootEl = document.documentElement;
    if (theme === "light") {
      rootEl.setAttribute("data-theme", "light");
    } else {
      rootEl.removeAttribute("data-theme");
    }
    return () => rootEl.removeAttribute("data-theme");
  }, [theme]);

  const light = theme === "light";

  return (
    <div className="app-shell" {...(light ? { "data-theme": "light" } : {})}>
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
          <button
            type="button"
            className="btn-ghost theme-toggle"
            aria-pressed={light}
            aria-label={light ? "Switch to dark theme" : "Switch to light theme"}
            onClick={() => setTheme((current) => (current === "dark" ? "light" : "dark"))}
          >
            {light ? "Dark" : "Light"}
          </button>
          <div>
            <span className="eyebrow">Run</span>
            <span className="mono" data-testid="run-id">
              {log.meta.run_id}
            </span>
          </div>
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

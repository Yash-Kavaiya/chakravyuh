import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { RunProvider } from "./components/RunContext";
import { loadRunLog } from "./console/dataAccess";
import { injectStyle } from "./console/style";
import type { RunLog } from "./console/types";
import "./index.css";

injectStyle();

function Root() {
  const [log, setLog] = useState<RunLog | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    loadRunLog().then(setLog).catch((err: Error) => setError(err.message));
  }, []);
  if (error) return <p className="boot-msg">Failed to load run log: {error}</p>;
  if (!log) return <p className="boot-msg">Loading run…</p>;
  return (
    <RunProvider log={log}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </RunProvider>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Root />
  </StrictMode>,
);

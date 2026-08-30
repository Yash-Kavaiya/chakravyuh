import { createContext, useContext, type ReactNode } from "react";
import type { RunLog } from "../console/types";

const Ctx = createContext<RunLog | null>(null);

export function RunProvider({ log, children }: { log: RunLog; children: ReactNode }) {
  return <Ctx.Provider value={log}>{children}</Ctx.Provider>;
}

export function useRunLog(): RunLog {
  const log = useContext(Ctx);
  if (!log) throw new Error("useRunLog must be used inside RunProvider");
  return log;
}

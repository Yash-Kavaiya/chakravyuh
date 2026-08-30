import { render, type RenderOptions } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { Chrome } from "../components/Chrome";
import { RunProvider } from "../components/RunContext";
import type { RunLog } from "../console/types";
import type { ReactElement } from "react";

export function renderWithRun(
  ui: ReactElement,
  log: RunLog,
  options?: { route?: string; path?: string } & Omit<RenderOptions, "wrapper">,
) {
  const route = options?.route ?? "/";
  const path = options?.path ?? "/";
  return render(ui, {
    ...options,
    wrapper: ({ children }) => (
      <RunProvider log={log}>
        <MemoryRouter initialEntries={[route]}>
          <Routes>
            <Route element={<Chrome />}>
              <Route path={path} element={children} />
            </Route>
          </Routes>
        </MemoryRouter>
      </RunProvider>
    ),
  });
}

import "@testing-library/jest-dom/vitest";
import { createElement } from "react";
import { vi } from "vitest";
import { injectStyle } from "../console/style";

injectStyle();

vi.mock("../components/PlotPanel", () => ({
  PlotPanel: ({ testId, figure }: { testId?: string; figure: { data: unknown[] } }) =>
    createElement("div", {
      "data-testid": testId ?? "plotly-chart",
      "data-traces": figure.data.length,
    }),
}));

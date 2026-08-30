import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Scoreboard } from "./Scoreboard";
import { loadFixture } from "../test/fixture";
import { renderWithRun } from "../test/render";

describe("Scoreboard", () => {
  it("renders eyebrow, hero figures, and chart against the fixture run", () => {
    renderWithRun(<Scoreboard />, loadFixture());
    expect(screen.getByText(/arbiter · closed loop/i)).toBeInTheDocument();
    expect(screen.getByTestId("hero-EVASION RATE")).toHaveTextContent("34%");
    expect(screen.getByTestId("hero-EVASION RATE")).toHaveTextContent("was 61%");
    expect(screen.getByTestId("hero-RECALL @ 1% FPR")).toHaveTextContent("84%");
    expect(screen.getByTestId("hero-SURVIVING VARIANTS")).toHaveTextContent("7");
    expect(screen.getByTestId("hero-SURVIVING VARIANTS")).toHaveTextContent("was 23");
    expect(screen.getByTestId("loop-chart")).toBeInTheDocument();
    expect(screen.getByTestId("agent-mesh")).toBeInTheDocument();
    expect(screen.getByTestId("run-id")).toHaveTextContent("demo-loop");
  });
});

import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SimStream } from "./SimStream";
import { loadFixture } from "../test/fixture";
import { renderWithRun } from "../test/render";

describe("SimStream", () => {
  it("renders fixture rows and a pause control", () => {
    renderWithRun(<SimStream autoPlay={false} />, loadFixture(), { route: "/sim", path: "/sim" });
    expect(screen.getByText(/red cell · generate/i)).toBeInTheDocument();
    expect(screen.getByTestId("sim-pause")).toBeInTheDocument();
    expect(screen.getAllByTestId("verdict-row").length).toBeGreaterThan(0);
  });
});

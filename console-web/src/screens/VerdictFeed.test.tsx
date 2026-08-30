import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { VerdictFeed } from "./VerdictFeed";
import { loadFixture } from "../test/fixture";
import { renderWithRun } from "../test/render";

describe("VerdictFeed", () => {
  it("shows strip KPIs including p99, a BLOCKED row, and expands SHAP", async () => {
    const user = userEvent.setup();
    renderWithRun(<VerdictFeed />, loadFixture(), { route: "/verdicts", path: "/verdicts" });
    expect(screen.getByText(/blue cell · defend/i)).toBeInTheDocument();
    expect(screen.getByTestId("kpi-strip")).toHaveTextContent("Volume scored");
    expect(screen.getByTestId("kpi-strip")).toHaveTextContent("Block rate");
    expect(screen.getByTestId("kpi-strip")).toHaveTextContent("FPR");
    expect(screen.getByTestId("p99-latency")).toHaveTextContent("4.1 ms");
    const blocked = screen.getAllByTestId("verdict-row").find((el) => el.dataset.band === "BLOCKED");
    expect(blocked).toBeDefined();
    await user.click(blocked!.querySelector("button")!);
    expect(screen.getByTestId("shap-panel")).toBeInTheDocument();
    expect(screen.getByTestId("shap-panel").textContent).toMatch(/beneficiary received/i);
    expect(screen.getByTestId("shap-panel").textContent).not.toMatch(/beneficiary_fanin/);
  });
});

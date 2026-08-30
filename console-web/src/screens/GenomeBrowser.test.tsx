import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { GenomeBrowser } from "./GenomeBrowser";
import { loadFixture } from "../test/fixture";
import { renderWithRun } from "../test/render";

describe("GenomeBrowser", () => {
  it("renders cards, filters, and a detail pane with sparkline", async () => {
    const user = userEvent.setup();
    renderWithRun(<GenomeBrowser />, loadFixture(), { route: "/genome", path: "/genome" });
    expect(screen.getByText(/recon · identify/i)).toBeInTheDocument();
    const cards = screen.getAllByTestId("genome-card");
    expect(cards.length).toBeGreaterThan(5);
    expect(screen.getByTestId("genome-detail")).toBeInTheDocument();
    expect(screen.getByTestId("recall-sparkline")).toBeInTheDocument();
    await user.selectOptions(screen.getByTestId("filter-status"), "EVADING");
    const evading = screen.getAllByTestId("genome-card");
    expect(evading.length).toBeGreaterThan(0);
    expect(evading.every((el) => el.dataset.status === "EVADING")).toBe(true);
  });
});

import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { loadFixture } from "../test/fixture";
import { renderWithRun } from "../test/render";

describe("Chrome theme toggle", () => {
  it("defaults to dark and sets data-theme=light on the shell", async () => {
    const user = userEvent.setup();
    const { container } = renderWithRun(<p>ok</p>, loadFixture());
    const shell = container.querySelector(".app-shell");
    expect(shell?.getAttribute("data-theme")).toBeNull();

    await user.click(screen.getByRole("button", { name: /switch to light theme/i }));
    expect(shell?.getAttribute("data-theme")).toBe("light");
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");

    await user.click(screen.getByRole("button", { name: /switch to dark theme/i }));
    expect(shell?.getAttribute("data-theme")).toBeNull();
  });
});

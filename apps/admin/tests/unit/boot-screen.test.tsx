import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import BootPage from "../../app/page";

describe("admin console boot screen", () => {
  it("introduces the staff console and reports the shell is serving", () => {
    render(<BootPage />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Trust & Safety" }),
    ).toBeVisible();
    expect(screen.getByText("Staff console is running")).toBeVisible();
  });
});

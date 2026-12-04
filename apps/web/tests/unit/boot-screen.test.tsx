import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import BootPage from "../../app/page";

describe("owner web boot screen", () => {
  it("introduces the product and reports the shell is serving", () => {
    render(<BootPage />);

    expect(
      screen.getByRole("heading", { level: 1, name: "Your shadow, in the room." }),
    ).toBeVisible();
    expect(screen.getByText("Owner web client is running")).toBeVisible();
  });
});

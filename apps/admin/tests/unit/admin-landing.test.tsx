import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AdminLandingPage from "../../app/admin/(console)/page";

const mocks = vi.hoisted(() => ({
  push: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push }),
}));

describe("Admin landing (Screen 20; FEAT-014)", () => {
  beforeEach(() => {
    mocks.push.mockReset();
  });

  it("renders the landing instead of a 404 and names where the queue arrives", () => {
    render(<AdminLandingPage />);

    expect(screen.getByRole("heading", { level: 1, name: "Cases" })).toBeVisible();
    expect(
      screen.getByText(/The case queue arrives with the Admin Console/),
    ).toBeVisible();
  });

  it("starts with Open case disabled until an identifier is entered", () => {
    render(<AdminLandingPage />);

    const open = screen.getByRole("button", { name: "Open case" });
    expect(open).toBeDisabled();

    fireEvent.change(screen.getByRole("textbox", { name: /Case identifier/ }), {
      target: { value: "   " },
    });
    expect(open).toBeDisabled();
  });

  it("opens the case detail for the entered identifier", () => {
    render(<AdminLandingPage />);

    fireEvent.change(screen.getByRole("textbox", { name: /Case identifier/ }), {
      target: { value: " case-1 " },
    });
    fireEvent.click(screen.getByRole("button", { name: "Open case" }));

    expect(mocks.push).toHaveBeenCalledWith("/admin/reports/case-1");
  });

  it("keeps a pasted identifier inside one path segment", () => {
    render(<AdminLandingPage />);

    fireEvent.change(screen.getByRole("textbox", { name: /Case identifier/ }), {
      target: { value: "cases/../audit" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Open case" }));

    expect(mocks.push).toHaveBeenCalledWith("/admin/reports/cases%2F..%2Faudit");
  });
});

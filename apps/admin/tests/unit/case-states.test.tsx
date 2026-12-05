import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import CaseLoading from "../../app/admin/(console)/reports/[caseId]/loading";
import { CaseFailure } from "../../components/case/case-failure";
import { CaseMissing } from "../../components/case/case-missing";
import { ConsoleShell } from "../../components/console/console-shell";

vi.mock("../../app/actions/sign-in", () => ({
  signOutStaffAction: vi.fn(),
}));

describe("Case Detail declared states (Screen 21)", () => {
  it("announces the loading state and renders skeleton geometry", () => {
    const { container } = render(<CaseLoading />);

    expect(screen.getByRole("status")).toHaveTextContent("Loading the case.");
    expect(container.querySelectorAll('[aria-hidden="true"]').length).toBeGreaterThan(0);
  });

  it("renders the not-found notice with the queue link", () => {
    render(<CaseMissing caseId="missing-1" />);

    expect(screen.getByRole("heading", { name: "Case not found" })).toBeVisible();
    expect(screen.getByText(/No case matches/)).toBeVisible();
    expect(screen.getByRole("link", { name: "Back to cases" })).toHaveAttribute(
      "href",
      "/admin",
    );
  });

  it("renders an inline error with retry for a transient failure", () => {
    render(
      <CaseFailure caseId="case-1" title="The case could not be loaded" body="Try later." />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent("The case could not be loaded");
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/admin/reports/case-1",
    );
  });

  it("does not offer retry on a role boundary", () => {
    render(
      <CaseFailure
        caseId="case-1"
        title="This case is outside your role"
        body="Ask a lead."
        retry={false}
      />,
    );

    expect(screen.queryByRole("link", { name: "Try again" })).toBeNull();
  });
});

describe("staff console chrome (FEAT-014)", () => {
  it("states the Support boundary once and keeps the shell", () => {
    render(
      <ConsoleShell
        staff={{ id: "staff-1", displayName: "Rae Molina", role: "support" }}
      >
        <p>Case content</p>
      </ConsoleShell>,
    );

    expect(screen.getByText("Rae Molina")).toBeVisible();
    expect(screen.getByText("Support")).toBeVisible();
    expect(screen.getByText(/Support access is read-only/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeVisible();
    expect(screen.getByText("Case content")).toBeVisible();
  });

  it("does not show the Support boundary to an analyst", () => {
    render(
      <ConsoleShell
        staff={{ id: "staff-2", displayName: "Ivo Park", role: "trust_safety" }}
      >
        <p>Case content</p>
      </ConsoleShell>,
    );

    expect(screen.getByText("Trust & Safety Analyst")).toBeVisible();
    expect(screen.queryByText(/Support access is read-only/)).toBeNull();
  });
});

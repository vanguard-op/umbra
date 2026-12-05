import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CaseDetailView } from "../../components/case/case-detail-view";
import { caseDetail, HOLD_ID, REPORT_ID } from "./fixtures";

const mocks = vi.hoisted(() => ({
  resolveCaseAction: vi.fn(),
  decideHoldAction: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("../../app/actions/cases", () => ({
  resolveCaseAction: mocks.resolveCaseAction,
  decideHoldAction: mocks.decideHoldAction,
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: mocks.refresh }),
}));

const NOW = new Date("2026-12-05T12:00:00.000Z");

function renderCase(
  role: "support" | "trust_safety" | "trust_safety_lead" = "trust_safety",
  detail = caseDetail(),
) {
  return render(<CaseDetailView detail={detail} caseId={REPORT_ID} role={role} now={NOW} />);
}

describe("Screen 21: Case Detail", () => {
  beforeEach(() => {
    mocks.resolveCaseAction.mockReset();
    mocks.decideHoldAction.mockReset();
    mocks.refresh.mockReset();
  });

  it("puts the reported or held message and its disclosure label in the first view", () => {
    renderCase();

    expect(screen.getByText("I have been thinking about ending it all tonight.")).toBeVisible();
    expect(screen.getAllByText("Written by a shadow").length).toBeGreaterThan(0);
    expect(screen.getByText("Reported message")).toBeVisible();
    expect(screen.getByText("Held for review")).toBeVisible();
    expect(screen.getByText("Held since")).toBeVisible();
    expect(screen.getByText("Score 0.87")).toBeVisible();
  });

  it("shows the held state with clear and block controls for an enforcer", () => {
    renderCase("trust_safety");

    expect(screen.getByRole("button", { name: "Clear hold" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Block message" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Resolve case" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Dismiss case" })).toBeVisible();
  });

  it("requires a reason before a hold decision can confirm", () => {
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Clear hold" }));

    const dialog = screen.getByText("Clear this safety hold").closest("dialog");
    expect(dialog).not.toBeNull();
    expect(
      within(dialog as HTMLElement).getByText(
        "A reason is required before you can confirm.",
      ),
    ).toBeVisible();
    expect(
      within(dialog as HTMLElement).getByRole("button", { name: "Clear hold" }),
    ).toBeDisabled();
  });

  it("renders a cleared hold read-only with the reviewer and time", () => {
    const detail = caseDetail();
    renderCase("trust_safety", {
      ...detail,
      hold: {
        ...detail.hold!,
        status: "cleared",
        reviewedByUserId: "staff-1",
        reviewedAt: "2026-12-05T11:40:00.000Z",
      },
    });

    expect(screen.getByText("Cleared", { selector: "span" })).toBeVisible();
    expect(screen.getByText("staff-1")).toBeVisible();
    expect(screen.getByText(/Decided 05 Dec 2026/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Clear hold" })).toBeNull();
  });

  it("renders a resolved case as read-only with its resolution time", () => {
    const detail = caseDetail();
    renderCase("trust_safety", {
      ...detail,
      report: {
        ...detail.report,
        status: "resolved",
        resolvedAt: "2026-12-05T11:45:00.000Z",
      },
      hold: { ...detail.hold!, status: "cleared", reviewedByUserId: "staff-1", reviewedAt: "2026-12-05T11:40:00.000Z" },
    });

    expect(screen.getByText("Resolved", { selector: "span" })).toBeVisible();
    expect(screen.getByText(/Closed 05 Dec 2026/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Resolve case" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Dismiss case" })).toBeNull();
  });

  it("shows the pseudonymous reporter reference and no identity for a deleted reporter", () => {
    const detail = caseDetail();
    renderCase("trust_safety", {
      ...detail,
      report: { ...detail.report, source: "user", reporterUserId: null },
      reporter: null,
      reporterAccountDeleted: true,
    });

    expect(screen.getByText("ref-anon-8c1")).toBeVisible();
    expect(screen.getByText(/reporter's account was deleted/)).toBeVisible();
    // No reporter identity survives: no email, photo, or reporter account panel.
    expect(screen.queryByText(/@/)).toBeNull();
    expect(screen.queryByRole("img")).toBeNull();
  });

  it("renders an unclassified hold with no score and keeps the message held", () => {
    const detail = caseDetail();
    renderCase("trust_safety", {
      ...detail,
      hold: { ...detail.hold!, category: "unclassified", severity: null },
    });

    expect(screen.getByText("Unclassified")).toBeVisible();
    expect(screen.getByText("No score")).toBeVisible();
    expect(screen.getByText(/could not run/)).toBeVisible();
    expect(screen.getAllByText("Held for review").length).toBeGreaterThan(0);
  });

  it("omits enforcement controls for Support and states the boundary", () => {
    renderCase("support");

    expect(screen.queryByRole("button", { name: "Clear hold" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Block message" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Resolve case" })).toBeNull();
    expect(screen.getByText(/role can read this hold but cannot decide it/)).toBeVisible();
    expect(screen.getByText(/role can read this case but cannot resolve it/)).toBeVisible();
  });

  it("names the hold identifier on the decision dialog", () => {
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Block message" }));

    const dialogText = screen.getByText("Block this message").closest("dialog");
    expect(dialogText).not.toBeNull();
    expect(within(dialogText as HTMLElement).getByText(`Hold ${HOLD_ID}`)).toBeVisible();
  });
});

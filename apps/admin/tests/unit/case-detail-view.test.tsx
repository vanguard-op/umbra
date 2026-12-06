import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CaseDetailView } from "../../components/case/case-detail-view";
import { caseDetail, HOLD_ID, REPORT_ID, report } from "./fixtures";

const navigation = vi.hoisted(() => ({ refresh: vi.fn() }));

vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
}));

const NOW = new Date("2026-12-05T12:00:00.000Z");

const resolveAction = vi.fn();
const decideHoldAction = vi.fn();
const suspendShadowAction = vi.fn();
const suspendAccountAction = vi.fn();
const warnAccountAction = vi.fn();

function renderCase(
  detail = caseDetail(),
  options: Readonly<{
    canResolve?: boolean;
    canDecideHold?: boolean;
    canEnforce?: boolean;
    backHref?: string;
  }> = {},
) {
  return render(
    <CaseDetailView
      detail={detail}
      now={NOW}
      canResolve={options.canResolve ?? true}
      canDecideHold={options.canDecideHold ?? true}
      canEnforce={options.canEnforce ?? true}
      resolveAction={resolveAction}
      decideHoldAction={decideHoldAction}
      suspendShadowAction={suspendShadowAction}
      suspendAccountAction={suspendAccountAction}
      warnAccountAction={warnAccountAction}
      backHref={options.backHref}
    />,
  );
}

describe("case detail (Screen 21; FEAT-011, FEAT-014)", () => {
  beforeEach(() => {
    navigation.refresh.mockReset();
    resolveAction.mockReset();
    decideHoldAction.mockReset();
    suspendShadowAction.mockReset();
    suspendAccountAction.mockReset();
    warnAccountAction.mockReset();
  });

  it("returns to the filtered queue from the breadcrumb", () => {
    renderCase(caseDetail(), { backHref: "/admin?priority=high" });

    expect(screen.getByRole("link", { name: "Cases" })).toHaveAttribute(
      "href",
      "/admin?priority=high",
    );
  });

  it("puts the reported message and its disclosure label first", () => {
    renderCase();

    const focus = screen.getByRole("region", { name: "Message under review" });
    expect(
      within(focus).getByText("I have been thinking about ending it all tonight."),
    ).toBeInTheDocument();
    expect(within(focus).getByText("Written by a shadow")).toBeInTheDocument();
    expect(within(focus).getByText("Held for review")).toBeInTheDocument();
    expect(within(focus).getByText("Held message")).toBeInTheDocument();
  });

  it("keeps the pseudonymous reference when the reporter account was deleted", () => {
    renderCase(
      caseDetail({
        report: report({
          source: "user",
          reporterUserId: null,
          reporterRef: "ref-anon-8c1",
        }),
        reporter: null,
        reporterAccountDeleted: true,
      }),
    );

    expect(screen.getByText("Reporter account deleted")).toBeInTheDocument();
    expect(screen.getByText("ref-anon-8c1")).toBeInTheDocument();
  });

  it("reads a resolved case as a record with its resolution time", () => {
    renderCase(
      caseDetail({
        report: report({
          status: "resolved",
          resolvedAt: "2026-12-05T11:00:00.000Z",
        }),
      }),
    );

    const decision = screen
      .getByRole("heading", { name: "Decision" })
      .closest("section");
    expect(decision).not.toBeNull();
    expect(within(decision as HTMLElement).getByText("Resolved")).toBeInTheDocument();
    expect(
      within(decision as HTMLElement).getByText("05 Dec 2026, 11:00 UTC"),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Resolve case" }),
    ).not.toBeInTheDocument();
  });

  it("shows a cleared hold with the reviewer and time, and no decision controls", () => {
    const detail = caseDetail();
    renderCase({
      ...detail,
      hold: {
        ...detail.hold!,
        status: "cleared",
        reviewedByUserId: "staff-9",
        reviewedAt: "2026-12-05T11:00:00.000Z",
      },
    });

    expect(screen.getByText("staff-9")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Clear hold" }),
    ).not.toBeInTheDocument();
  });

  it("keeps an unclassified hold visible with no score", () => {
    const detail = caseDetail();
    renderCase({
      ...detail,
      hold: {
        ...detail.hold!,
        category: "unclassified",
        severity: null,
      },
    });

    expect(screen.getAllByText("No score").length).toBeGreaterThan(0);
    expect(
      screen.getByText(/could not classify this message/),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Clear hold" })).toBeInTheDocument();
  });

  it("omits enforcement controls for a Support reader", () => {
    renderCase(caseDetail(), { canResolve: false, canDecideHold: false });

    expect(
      screen.queryByRole("button", { name: "Resolve case" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Clear hold" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText("Awaiting a Trust & Safety reviewer."),
    ).toBeInTheDocument();
  });

  it("disables the resolution confirm until a reason is entered", async () => {
    resolveAction.mockResolvedValue({ ok: true });
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Resolve case" }));
    const dialog = screen.getByRole("dialog", { name: "Resolve case" });
    const confirm = within(dialog).getByRole("button", { name: "Resolve case" });
    expect(confirm).toBeDisabled();

    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "Reviewed the thread" },
    });
    expect(confirm).toBeEnabled();
    fireEvent.click(confirm);

    await waitFor(() =>
      expect(resolveAction).toHaveBeenCalledWith({
        caseId: REPORT_ID,
        status: "resolved",
        reason: "Reviewed the thread",
      }),
    );
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("disables the hold confirm until a reason is entered", async () => {
    decideHoldAction.mockResolvedValue({ ok: true });
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Clear hold" }));
    const dialog = screen.getByRole("dialog", { name: "Clear hold" });
    const confirm = within(dialog).getByRole("button", { name: "Clear hold" });
    expect(confirm).toBeDisabled();

    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "No risk after review" },
    });
    fireEvent.click(confirm);

    await waitFor(() =>
      expect(decideHoldAction).toHaveBeenCalledWith({
        caseId: REPORT_ID,
        holdId: HOLD_ID,
        status: "cleared",
        reason: "No risk after review",
      }),
    );
    expect(navigation.refresh).toHaveBeenCalled();
  });
});

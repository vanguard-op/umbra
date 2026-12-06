import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CaseDetailView } from "../../components/case/case-detail-view";
import type { EnforcementOutcome } from "../../lib/enforcement";
import { caseDetail, REPORT_ID } from "./fixtures";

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

function renderCase(options: Readonly<{ canEnforce?: boolean }> = {}) {
  return render(
    <CaseDetailView
      detail={caseDetail()}
      now={NOW}
      canResolve={options.canEnforce ?? true}
      canDecideHold={options.canEnforce ?? true}
      canEnforce={options.canEnforce ?? true}
      resolveAction={resolveAction}
      decideHoldAction={decideHoldAction}
      suspendShadowAction={suspendShadowAction}
      suspendAccountAction={suspendAccountAction}
      warnAccountAction={warnAccountAction}
    />,
  );
}

describe("case account enforcement (Screen 21; FEAT-014)", () => {
  beforeEach(() => {
    navigation.refresh.mockReset();
    resolveAction.mockReset();
    decideHoldAction.mockReset();
    suspendShadowAction.mockReset();
    suspendAccountAction.mockReset();
    warnAccountAction.mockReset();
  });

  it("omits every suspension and warning control for a Support reader", () => {
    renderCase({ canEnforce: false });

    expect(
      screen.queryByRole("button", { name: "Suspend shadow" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Suspend account" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Warn account" }),
    ).not.toBeInTheDocument();
  });

  it("requires a reason before suspending a shadow and reports success", async () => {
    suspendShadowAction.mockResolvedValue({ ok: true });
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Suspend shadow" }));
    const dialog = screen.getByRole("dialog", { name: "Suspend shadow" });
    const confirm = within(dialog).getByRole("button", {
      name: "Suspend shadow",
    });
    expect(confirm).toBeDisabled();

    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "The shadow encouraged self-harm." },
    });
    expect(confirm).toBeEnabled();
    fireEvent.click(confirm);

    await waitFor(() =>
      expect(suspendShadowAction).toHaveBeenCalledWith({
        caseId: REPORT_ID,
        shadowId: "shadow-1",
        reason: "The shadow encouraged self-harm.",
      }),
    );
    expect(
      await screen.findByText("Shadow suspended. The audit entry is written."),
    ).toBeInTheDocument();
    expect(navigation.refresh).toHaveBeenCalled();
  });

  it("shows the submitting state while a suspension is in flight", async () => {
    let settle: (outcome: EnforcementOutcome) => void = () => undefined;
    suspendAccountAction.mockReturnValue(
      new Promise<EnforcementOutcome>((resolve) => {
        settle = resolve;
      }),
    );
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Suspend account" }));
    const dialog = screen.getByRole("dialog", { name: "Suspend account" });
    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "Repeated impersonation." },
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Suspend account" }),
    );

    expect(
      within(dialog).getByRole("button", { name: "Applying…" }),
    ).toBeDisabled();

    settle({ ok: true });
    await waitFor(() => expect(navigation.refresh).toHaveBeenCalled());
  });

  it("renders a conflict from a concurrent reviewer", async () => {
    suspendAccountAction.mockResolvedValue({ ok: false, code: "conflict" });
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Suspend account" }));
    const dialog = screen.getByRole("dialog", { name: "Suspend account" });
    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "Account already reviewed." },
    });
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Suspend account" }),
    );

    expect(
      await screen.findByText(/Another reviewer already decided this/),
    ).toBeInTheDocument();
    expect(navigation.refresh).not.toHaveBeenCalled();
  });

  it("renders an audit-store outage as a blocked warning", async () => {
    warnAccountAction.mockResolvedValue({ ok: false, code: "unavailable" });
    renderCase();

    fireEvent.click(screen.getByRole("button", { name: "Warn account" }));
    const dialog = screen.getByRole("dialog", { name: "Warn account" });
    fireEvent.change(within(dialog).getByLabelText("Reason"), {
      target: { value: "First breach of the contact policy." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Record warning" }));

    expect(await screen.findByText(/audit store is unavailable/i)).toBeInTheDocument();
    expect(warnAccountAction).toHaveBeenCalledWith({
      caseId: REPORT_ID,
      userId: "owner-1",
      reason: "First breach of the contact policy.",
    });
  });
});

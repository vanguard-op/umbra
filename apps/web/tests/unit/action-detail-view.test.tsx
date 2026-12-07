import { fireEvent, render, screen } from "@testing-library/react";
import type { ComponentProps, ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...rest
  }: { href: string; children: ReactNode } & Record<string, unknown>) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const refresh = vi.hoisted(() => vi.fn());
const dispatch = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh }),
}));

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import { ActionDetailView } from "../../app/(owner)/activity/[actionId]/action-detail-view";
import { actionRecord, approvalRecord } from "./activity-fixtures";

const onUndo = vi.fn();
const onAuthenticate = vi.fn();

function renderDetail(
  overrides: Partial<ComponentProps<typeof ActionDetailView>> = {},
) {
  return render(
    <ActionDetailView
      action={actionRecord()}
      approvals={[approvalRecord()]}
      approvalsError={false}
      locale="en-US"
      timeZone="Etc/UTC"
      onUndo={onUndo}
      onAuthenticate={onAuthenticate}
      {...overrides}
    />,
  );
}

beforeEach(() => {
  onUndo.mockReset();
  refresh.mockReset();
  dispatch.mockReset();
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("ActionDetailView (Screen 16)", () => {
  it("puts the result and the undo control first and supporting history beneath", () => {
    renderDetail();

    expect(
      screen.getByRole("heading", { name: "Book the corner table for four." }),
    ).toBeInTheDocument();
    expect(screen.getByText("Executed")).toBeInTheDocument();
    expect(screen.getByText("provider-123")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Undo this action" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the conversation" })).toHaveAttribute(
      "href",
      "/threads/thread-1",
    );
    expect(screen.getByText("Approved")).toBeInTheDocument();
    expect(screen.getByText("Looks right.")).toBeInTheDocument();
  });

  it("removes the undo control and explains the manual path when the provider cannot reverse it", () => {
    renderDetail({ action: actionRecord({ reversible: false }) });

    expect(
      screen.queryByRole("button", { name: "Undo this action" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText("Stripe will not refund this payment."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Ask The Corner Table for a refund/),
    ).toBeInTheDocument();
  });

  it("explains that a proposal has nothing to undo yet", () => {
    renderDetail({
      action: actionRecord({ status: "proposed", executedAt: undefined }),
    });

    expect(screen.getByText("There is nothing to undo.")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Undo this action" }),
    ).not.toBeInTheDocument();
  });

  it("keeps the action executed and shows the recovery note when undo fails", async () => {
    onUndo.mockResolvedValue({ ok: false, code: "conflict" });
    renderDetail();

    fireEvent.click(screen.getByRole("button", { name: "Undo this action" }));

    expect(
      await screen.findByText("The action could not be undone."),
    ).toBeInTheDocument();
    expect(screen.getByText(/changed before the undo arrived/)).toBeInTheDocument();
    expect(onUndo).toHaveBeenCalledWith(
      expect.objectContaining({ actionId: "action-1" }),
    );
  });

  it("announces a confirmed undo and refreshes the record", async () => {
    onUndo.mockResolvedValue({
      ok: true,
      action: actionRecord({ status: "undone" }),
    });
    renderDetail();

    fireEvent.click(screen.getByRole("button", { name: "Undo this action" }));

    expect(
      await screen.findByText("This purchase has been refunded in full."),
    ).toBeInTheDocument();
    expect(refresh).toHaveBeenCalled();
    expect(dispatch).toHaveBeenCalledWith("action_undone", {
      category: "purchase",
      status: "undone",
    });
  });

  it("keeps the result usable when the approval history fails to load", () => {
    renderDetail({ approvals: [], approvalsError: true });

    expect(screen.getByText("The approval history could not load.")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Book the corner table for four." }),
    ).toBeInTheDocument();
  });
});

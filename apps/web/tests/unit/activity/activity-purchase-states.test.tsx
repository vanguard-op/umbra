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

vi.mock("../../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

import { ActionDetailView } from "../../../app/(owner)/activity/[actionId]/action-detail-view";
import { actionRecord, actionVersion } from "../activity-fixtures";

const PURCHASE = {
  merchant: "Café Lumen",
  amountCents: 2_450,
  currency: "EUR",
} as const;

const onUndo = vi.fn();
const onAuthenticate = vi.fn();

function purchaseAction(overrides: Partial<Parameters<typeof actionRecord>[0]> = {}) {
  return actionRecord({
    category: "purchase",
    targetService: "stripe",
    parameters: PURCHASE,
    costCents: 2_450,
    versions: [
      actionVersion({
        description: "Pay for the tasting menu.",
        parameters: PURCHASE,
        costCents: 2_450,
      }),
    ],
    ...overrides,
  });
}

function renderDetail(
  overrides: Partial<ComponentProps<typeof ActionDetailView>> = {},
) {
  return render(
    <ActionDetailView
      action={purchaseAction({ description: "Pay for the tasting menu." })}
      approvals={[]}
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
  onAuthenticate.mockReset();
  refresh.mockReset();
  dispatch.mockReset();
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("Action Detail purchase states (Screen 16, FEAT-006, NFR-040)", () => {
  it("shows the pending charge, the reason, and the authentication handoff while authenticating", () => {
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "authenticating",
        reversible: false,
        executedAt: undefined,
      }),
    });

    expect(screen.getByText("Authenticating")).toBeInTheDocument();
    expect(screen.getByText("Pending charge")).toBeInTheDocument();
    expect(screen.getAllByText("€24.50").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Café Lumen").length).toBeGreaterThan(0);
    expect(
      screen.getByText(/asked Stripe to confirm this payment with strong customer authentication/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Continue authentication" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Not completed")).toBeInTheDocument();
    expect(
      screen.getByText(/Nothing is charged until Stripe confirms the payment/),
    ).toBeInTheDocument();
    expect(
      screen.getByText("The charge is waiting on authentication."),
    ).toBeInTheDocument();
  });

  it("asks the server for a fresh handoff at tap time and leaves for Stripe", async () => {
    onAuthenticate.mockResolvedValue({
      ok: true,
      url: "https://checkout.stripe.test/authenticate",
      expiresAt: "2026-12-06T10:00:00.000Z",
    });
    renderDetail({
      action: purchaseAction({ status: "authenticating", reversible: false }),
    });

    fireEvent.click(
      screen.getByRole("button", { name: "Continue authentication" }),
    );

    expect(onAuthenticate).toHaveBeenCalledWith({ actionId: "action-1" });
    // jsdom cannot navigate; the pending label proves the browser is leaving for Stripe.
    expect(
      await screen.findByRole("button", { name: "Opening Stripe" }),
    ).toBeDisabled();
  });

  it("explains a forbidden handoff without claiming the charge succeeded", async () => {
    onAuthenticate.mockResolvedValue({ ok: false, code: "forbidden" });
    renderDetail({
      action: purchaseAction({ status: "authenticating", reversible: false }),
    });

    fireEvent.click(
      screen.getByRole("button", { name: "Continue authentication" }),
    );

    expect(
      await screen.findByText("Stripe could not open the authentication step."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Reconnect Stripe in Connections/),
    ).toBeInTheDocument();
    expect(screen.getByText("Authenticating")).toBeInTheDocument();
  });

  it("waits for a connection before opening the handoff", () => {
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });
    renderDetail({
      action: purchaseAction({ status: "authenticating", reversible: false }),
    });

    expect(
      screen.getByRole("button", { name: "Continue authentication" }),
    ).toBeDisabled();
    expect(
      screen.getByText("Authentication waits until you reconnect."),
    ).toBeInTheDocument();
  });

  it("names the abandoned challenge and shows no charge", () => {
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "failed",
        reversible: false,
        executedAt: undefined,
        failureReason: "Authentication was not completed.",
      }),
    });

    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(
      screen.getByText("This purchase did not complete."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Authentication was not completed."),
    ).toBeInTheDocument();
    expect(screen.getByText("Nothing was charged")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Undo this action" }),
    ).not.toBeInTheDocument();
  });

  it("names a declined card when the action carries no reason", () => {
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "failed",
        reversible: false,
        executedAt: undefined,
      }),
    });

    expect(
      screen.getByText(/Stripe declined the card, or the authentication step was abandoned or expired/),
    ).toBeInTheDocument();
    expect(screen.getByText("Nothing was charged")).toBeInTheDocument();
  });

  it("shows the full refund once Stripe confirms the reversal", () => {
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "undone",
        reversible: true,
      }),
    });

    expect(
      screen.getByText("This purchase has been refunded in full."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Stripe returned the full amount to the original payment method.",
      ),
    ).toBeInTheDocument();
  });

  it("removes Undo and gives the merchant and issuer path when Stripe will not refund", () => {
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "executed",
        reversible: false,
      }),
    });

    expect(
      screen.queryByRole("button", { name: "Undo this action" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText("Stripe will not refund this payment."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Ask Café Lumen for a refund/),
    ).toBeInTheDocument();
    expect(screen.getByText(/contact your card issuer/)).toBeInTheDocument();
  });

  it("keeps the purchase executed and gives the recovery note when a refund is rejected", async () => {
    onUndo.mockResolvedValue({ ok: false, code: "conflict" });
    renderDetail({
      action: purchaseAction({
        description: "Pay for the tasting menu.",
        status: "executed",
        reversible: true,
      }),
    });

    fireEvent.click(screen.getByRole("button", { name: "Undo this action" }));

    expect(
      await screen.findByText("The action could not be undone."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/ask the merchant about a refund/),
    ).toBeInTheDocument();
    expect(onUndo).toHaveBeenCalledWith(
      expect.objectContaining({ actionId: "action-1" }),
    );
  });
});

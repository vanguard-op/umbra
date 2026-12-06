import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const consentActions = vi.hoisted(() => ({
  resolveInviteAction: vi.fn(),
  declineInviteAction: vi.fn(),
  switchAccountAction: vi.fn(),
}));

vi.mock("../../app/(consent)/invite/[token]/consent-actions", () => consentActions);

import { ConsentForm } from "../../app/(consent)/invite/[token]/consent-form";
import { InviteConsentView } from "../../app/(consent)/invite/[token]/invite-consent-view";

const EXPIRES_AT = "2030-01-01T00:00:00.000Z";

function setOnline(value: boolean) {
  Object.defineProperty(navigator, "onLine", {
    configurable: true,
    value,
  });
}

beforeEach(() => {
  consentActions.resolveInviteAction.mockReset();
  consentActions.declineInviteAction.mockReset();
  consentActions.switchAccountAction.mockReset();
  consentActions.resolveInviteAction.mockResolvedValue({ ok: true });
  consentActions.declineInviteAction.mockResolvedValue({ ok: true });
  consentActions.switchAccountAction.mockResolvedValue(undefined);
  setOnline(true);
});

afterEach(() => {
  setOnline(true);
});

describe("Recipient invite and consent (Flow 2, Screen 10)", () => {
  it("names the inviter and returns the signed-out visitor to Welcome with this invite", () => {
    render(
      <InviteConsentView
        state={{ kind: "signed-out", token: "token-1", inviterName: "Dana Whitfield" }}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Dana Whitfield invited you to Umbra." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Continue" })).toHaveAttribute(
      "href",
      `/welcome?next=${encodeURIComponent("/invite/token-1")}`,
    );
    expect(screen.getByText(/come back to this page to decide/)).toBeInTheDocument();
  });

  it("selects one-time consent by default and keeps a stable key per scope", async () => {
    render(
      <ConsentForm
        token="token-1"
        inviterName="Dana Whitfield"
        viewerName="Jonas Weber"
        expiresAt={EXPIRES_AT}
      />,
    );

    expect(screen.getByRole("radio", { name: /For one conversation/ })).toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: "Accept invitation" }));

    await waitFor(() => expect(consentActions.resolveInviteAction).toHaveBeenCalledTimes(1));
    const call = consentActions.resolveInviteAction.mock.calls[0]?.[0] as {
      token: string;
      shadowConsent: string;
      idempotencyKey: string;
    };
    expect(call.token).toBe("token-1");
    expect(call.shadowConsent).toBe("one_time");
    expect(call.idempotencyKey.length).toBeGreaterThan(0);
  });

  it("can decline without a reason and then switch accounts", async () => {
    render(
      <ConsentForm
        token="token-1"
        inviterName="Dana Whitfield"
        viewerName="Jonas Weber"
        expiresAt={EXPIRES_AT}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    await waitFor(() => expect(consentActions.declineInviteAction).toHaveBeenCalledTimes(1));
    expect(consentActions.declineInviteAction).toHaveBeenCalledWith({
      token: "token-1",
      idempotencyKey: expect.any(String),
    });

    fireEvent.click(screen.getByRole("button", { name: "Use a different account" }));
    await waitFor(() =>
      expect(consentActions.switchAccountAction).toHaveBeenCalledWith("/invite/token-1"),
    );
  });

  it("disables the write with a reason when the visitor is offline", () => {
    setOnline(false);

    render(
      <ConsentForm
        token="token-1"
        inviterName="Dana Whitfield"
        viewerName="Jonas Weber"
        expiresAt={EXPIRES_AT}
      />,
    );

    expect(screen.getByText("You're offline")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Accept invitation" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Decline" })).toBeDisabled();
  });

  it("shows the expired or used invitation state with a way back", () => {
    render(<InviteConsentView state={{ kind: "invalid" }} />);

    expect(
      screen.getByRole("heading", { level: 1, name: "This invitation is no longer available." }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Go to Umbra" })).toHaveAttribute(
      "href",
      "/welcome",
    );
  });

  it("asks a pending account to confirm its age before consent", () => {
    render(
      <InviteConsentView
        state={{ kind: "pending-age", token: "token-1", inviterName: "Dana Whitfield" }}
      />,
    );

    expect(
      screen.getByRole("link", { name: "Confirm your age" }),
    ).toHaveAttribute("href", `/age?next=${encodeURIComponent("/invite/token-1")}`);
  });
});

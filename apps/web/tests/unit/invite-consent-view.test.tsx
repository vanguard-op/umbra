import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { InviteConsentView } from "../../app/(consent)/invite/[token]/invite-consent-view";

const actions = vi.hoisted(() => ({
  resolveInviteAction: vi.fn(),
  declineInviteAction: vi.fn(),
  switchAccountAction: vi.fn(),
}));

vi.mock("../../app/(consent)/invite/[token]/consent-actions", () => actions);

beforeEach(() => {
  actions.resolveInviteAction.mockReset();
  actions.resolveInviteAction.mockResolvedValue({ ok: true });
  actions.declineInviteAction.mockReset();
  actions.declineInviteAction.mockResolvedValue({ ok: true });
  actions.switchAccountAction.mockReset();
});

describe("InviteConsentView", () => {
  it("names the inviter and routes a signed-out visitor into account creation or sign-in", () => {
    render(
      <InviteConsentView
        state="signed-out"
        token="token-1"
        inviterName="Dana Whitfield"
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Dana Whitfield invited you to Umbra." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Continue" })).toHaveAttribute(
      "href",
      "/welcome?next=%2Finvite%2Ftoken-1",
    );
    expect(screen.getByText("You'll come back to this page to decide.")).toBeVisible();
  });

  it("asks the inviter's own account to share the link instead", () => {
    render(
      <InviteConsentView
        state="own"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Dana Whitfield"
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "This is your own invitation." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Manage invitations" })).toHaveAttribute(
      "href",
      "/friends/invite",
    );
  });

  it("shows the consent step with one-time consent selected by default", () => {
    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Connect with Dana Whitfield?" }),
    ).toBeVisible();
    expect(screen.getByRole("radio", { name: /Just this once/ })).toBeChecked();
    expect(screen.getByText("Signed in as Jonas Weber.")).toBeVisible();
    expect(screen.getByRole("button", { name: "Use a different account" })).toBeVisible();
  });

  it("resolves the invitation with the chosen scope", async () => {
    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    fireEvent.click(screen.getByRole("radio", { name: /Until I withdraw/ }));
    fireEvent.click(screen.getByRole("button", { name: "Accept invitation" }));

    await waitFor(() => {
      expect(actions.resolveInviteAction).toHaveBeenCalledWith({
        token: "token-1",
        shadowConsent: "persistent",
        idempotencyKey: expect.any(String),
      });
    });
  });

  it("declines the invitation", async () => {
    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Decline" }));

    await waitFor(() => {
      expect(actions.declineInviteAction).toHaveBeenCalledWith({
        token: "token-1",
        idempotencyKey: expect.any(String),
      });
    });
  });

  it("opens the same consent disclosure Screen 10 shows", async () => {
    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "What this allows" }));

    await waitFor(() => {
      expect(screen.getByRole("dialog")).toHaveAttribute("open");
    });
    expect(screen.getByRole("dialog")).toHaveTextContent(
      "The preferences you have already shared with your shadow.",
    );
  });

  it("turns an expired or used link into a fresh-invite prompt", () => {
    render(<InviteConsentView state="invalid" token="token-1" />);

    expect(
      screen.getByRole("heading", { level: 1, name: "This invitation is no longer available." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Go to Umbra" })).toHaveAttribute(
      "href",
      "/welcome",
    );
  });

  it("offers a retry when the invitation cannot load", () => {
    render(<InviteConsentView state="error" token="token-1" />);

    expect(
      screen.getByRole("heading", { level: 1, name: "The invitation could not load." }),
    ).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/invite/token-1",
    );
  });

  it("surfaces a typed failure from the resolve action", async () => {
    actions.resolveInviteAction.mockResolvedValue({ ok: false, code: "conflict" });

    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Accept invitation" }));

    expect(
      await screen.findByRole("alert"),
    ).toHaveTextContent("This invitation was already used or has expired.");
  });

  it("disables acceptance offline and says why", () => {
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });

    render(
      <InviteConsentView
        state="consent"
        token="token-1"
        inviterName="Dana Whitfield"
        currentName="Jonas Weber"
      />,
    );

    expect(screen.getByRole("button", { name: "Accept invitation" })).toBeDisabled();
    expect(screen.getByText("You're offline")).toBeVisible();

    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: true,
    });
  });
});

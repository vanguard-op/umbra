import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const createInvite = vi.hoisted(() => vi.fn());
const writeText = vi.hoisted(() => vi.fn());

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

vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: vi.fn() }),
}));

vi.mock("../../app/(owner)/friends/actions", () => ({
  createInviteAction: createInvite,
  decideFriendshipAction: vi.fn(),
}));

import { InviteFriendView } from "../../app/(owner)/friends/invite/invite-view";
import { inviteItem } from "./friends-fixtures";

const NOW = "2026-12-06T12:00:00.000Z";

function renderInvite(invites = [inviteItem("invite-1")]) {
  return render(
    <InviteFriendView
      initialInvites={invites}
      initialNow={NOW}
      locale="en-US"
      recentError={false}
    />,
  );
}

beforeEach(() => {
  // The view refreshes its clock to Date.now() on mount, so freeze the browser
  // clock at the fixture time; without it the fixed expiry turns "Expired" the
  // moment the real date passes 2026-12-08 (Screen 11).
  vi.useFakeTimers({ now: new Date(NOW), shouldAdvanceTime: true });
  createInvite.mockReset();
  writeText.mockReset();
  writeText.mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText },
  });
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
});

afterEach(() => {
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
  vi.useRealTimers();
});

describe("InviteFriendView (Screen 11)", () => {
  it("starts with the create prompt and a disabled Copy", () => {
    renderInvite([]);

    expect(screen.getByRole("button", { name: "Copy link" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Create invite link" })).toBeEnabled();
  });

  it("creates a link, then copies it and confirms politely", async () => {
    createInvite.mockResolvedValue({
      ok: true,
      invite: inviteItem("invite-new"),
      token: "token-1",
    });
    renderInvite([]);

    fireEvent.click(screen.getByRole("button", { name: "Create invite link" }));

    const field = await screen.findByDisplayValue(/\/invite\/token-1$/);
    expect(field).toHaveValue(`${window.location.origin}/invite/token-1`);

    fireEvent.click(screen.getByRole("button", { name: "Copy link" }));

    await waitFor(() =>
      expect(writeText).toHaveBeenCalledWith(`${window.location.origin}/invite/token-1`),
    );
    expect(await screen.findByText("Link copied.")).toBeInTheDocument();
  });

  it("shows the expired field and a regenerate action for a lapsed link", async () => {
    createInvite.mockResolvedValue({
      ok: true,
      invite: inviteItem("invite-old", { expiresAt: "2020-01-01T00:00:00.000Z" }),
      token: "token-old",
    });
    renderInvite([]);

    fireEvent.click(screen.getByRole("button", { name: "Create invite link" }));

    expect(await screen.findByPlaceholderText("Expired")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create a new link" })).toBeInTheDocument();
    expect(screen.getByText("This link expired. Create a new one when you are ready.")).toBeInTheDocument();
  });

  it("validates the email alternative before sending", () => {
    createInvite.mockClear();
    renderInvite([]);

    fireEvent.change(screen.getByLabelText("Their email address"), {
      target: { value: "not-an-email" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send email invite" }));

    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(createInvite).not.toHaveBeenCalled();
  });

  it("lists recent invitations with their status and expiry", () => {
    renderInvite([
      inviteItem("invite-1"),
      {
        ...inviteItem("invite-2", { status: "resolved", invitedEmail: "sam@example.com" }),
        resolvedAt: "2026-12-05T10:00:00.000Z",
      },
    ]);

    expect(screen.getByText("Link invitation")).toBeInTheDocument();
    expect(screen.getByText("sam@example.com")).toBeInTheDocument();
    expect(screen.getByText("Accepted")).toBeInTheDocument();
    expect(screen.getByText("Expires Dec 8")).toBeInTheDocument();
    expect(screen.getByText("Accepted Dec 5")).toBeInTheDocument();
  });

  it("disables creating a link while offline", () => {
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });
    renderInvite([]);

    expect(screen.getByRole("button", { name: "Create invite link" })).toBeDisabled();
    expect(screen.getByText("You're offline", { selector: "p" })).toBeInTheDocument();
  });
});

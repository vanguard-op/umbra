import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { InviteComposer } from "../../app/(owner)/friends/invite/invite-composer";
import type { InviteComposerProps } from "../../app/(owner)/friends/invite/invite-composer";
import { inviteItem } from "./friends-fixtures";

const actions = vi.hoisted(() => ({
  createInviteAction: vi.fn(),
}));

const navigation = vi.hoisted(() => ({
  refresh: vi.fn(),
}));

vi.mock("../../app/(owner)/friends/actions", () => actions);
vi.mock("next/navigation", () => ({
  useRouter: () => ({ refresh: navigation.refresh }),
}));

function renderComposer(overrides: Partial<InviteComposerProps> = {}) {
  return render(
    <InviteComposer
      invites={[]}
      invitesError={false}
      locale="en-US"
      {...overrides}
    />,
  );
}

function linkField(): HTMLInputElement {
  return screen.getByLabelText("Single-use link") as HTMLInputElement;
}

beforeEach(() => {
  actions.createInviteAction.mockReset();
  actions.createInviteAction.mockResolvedValue({
    ok: true,
    invite: inviteItem("invite-1"),
    token: "token-1",
  });
  navigation.refresh.mockReset();

  Object.defineProperty(window.navigator, "clipboard", {
    configurable: true,
    value: { writeText: vi.fn().mockResolvedValue(undefined) },
  });
});

afterEach(() => {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("InviteComposer", () => {
  it("starts with the create prompt and a disabled copy action", () => {
    renderComposer();

    expect(screen.getByRole("button", { name: "Copy link" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Create invite link" })).toBeEnabled();
    expect(screen.getByText("No invitations yet.")).toBeVisible();
  });

  it("shows the created link and copies it", async () => {
    renderComposer();

    fireEvent.click(screen.getByRole("button", { name: "Create invite link" }));

    await waitFor(() => expect(linkField().value).toContain("/invite/token-1"));
    expect(actions.createInviteAction).toHaveBeenCalledWith();
    expect(navigation.refresh).toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Copy link" }));

    await waitFor(() => {
      expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
        expect.stringContaining("/invite/token-1"),
      );
    });
    expect(await screen.findByText("Link copied.")).toBeVisible();
  });

  it("shows the expired field state with a regenerate action", async () => {
    actions.createInviteAction.mockResolvedValue({
      ok: true,
      invite: inviteItem("invite-1", { expiresAt: "2020-01-01T00:00:00.000Z" }),
      token: "token-expired",
    });

    renderComposer();
    fireEvent.click(screen.getByRole("button", { name: "Create invite link" }));

    expect(await screen.findByText(/This link expired/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Create a new link" })).toBeEnabled();
  });

  it("rejects an invalid email before calling the gateway", async () => {
    const { container } = renderComposer();

    fireEvent.change(screen.getByLabelText("Their email address"), {
      target: { value: "not-an-email" },
    });
    const form = container.querySelector("form");
    if (form === null) throw new Error("Email form is missing.");
    fireEvent.submit(form);

    expect(await screen.findByText("Enter a valid email address.")).toBeVisible();
    expect(actions.createInviteAction).not.toHaveBeenCalled();
  });

  it("sends an email invitation and confirms the address", async () => {
    const { container } = renderComposer();

    fireEvent.change(screen.getByLabelText("Their email address"), {
      target: { value: "friend@example.com" },
    });
    const form = container.querySelector("form");
    if (form === null) throw new Error("Email form is missing.");
    fireEvent.submit(form);

    await waitFor(() => {
      expect(actions.createInviteAction).toHaveBeenCalledWith({
        invitedEmail: "friend@example.com",
      });
    });
    expect(
      await screen.findByText("Invitation sent to friend@example.com."),
    ).toBeVisible();
  });

  it("reports a failed link creation with an inline retry", async () => {
    actions.createInviteAction.mockResolvedValue({ ok: false, code: "offline" });

    renderComposer();
    fireEvent.click(screen.getByRole("button", { name: "Create invite link" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("You're offline");
    expect(screen.getByRole("button", { name: "Try again" })).toBeVisible();
  });

  it("disables invitation writes while offline", () => {
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });

    renderComposer();

    expect(screen.getByRole("button", { name: "Create invite link" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Send email invite" })).toBeDisabled();
    expect(screen.getByText("You're offline")).toBeVisible();
  });

  it("lists recent invitations with their status and expiry", () => {
    renderComposer({
      invites: [
        inviteItem("invite-1", { invitedEmail: "friend@example.com" }),
        inviteItem("invite-2", {
          status: "expired",
          expiresAt: "2026-11-01T10:00:00.000Z",
        }),
      ],
    });

    expect(screen.getByText("friend@example.com")).toBeVisible();
    expect(screen.getByText("Waiting")).toBeVisible();
    expect(screen.getByText("Expired")).toBeVisible();
    expect(screen.getByText(/Expires/)).toBeVisible();
    expect(screen.getByText("Link invitation")).toBeVisible();
  });

  it("reports a failed recent-invite read with a retry link", () => {
    renderComposer({ invitesError: true });

    expect(screen.getByRole("alert")).toHaveTextContent("Recent invitations could not load.");
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/friends/invite",
    );
  });
});

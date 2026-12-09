import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

const actions = vi.hoisted(() => ({
  blockFriendAction: vi.fn(),
  unblockFriendAction: vi.fn(),
  decideFriendshipAction: vi.fn(),
  createInviteAction: vi.fn(),
  updateFriendshipConsentAction: vi.fn(),
  revokeFriendshipAction: vi.fn(),
}));

vi.mock("../../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch: vi.fn(),
    setConsent: vi.fn(),
    identify: vi.fn(),
    reportError: vi.fn(),
  }),
}));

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

vi.mock("../../../app/(owner)/friends/actions", () => actions);

import {
  FriendsView,
  type FriendRowView,
} from "../../../app/(owner)/friends/friends-view";

function friend(overrides: Partial<FriendRowView> = {}): FriendRowView {
  return {
    id: "friendship-1",
    userId: "them",
    name: "Mira Chen",
    initials: "MC",
    consent: "persistent",
    consentLabel: "Persistent consent",
    consentDetail: "Shadows keep talking until you withdraw.",
    connectedLabel: "Connected Nov 20",
    canChangeConsent: false,
    block: null,
    blockedAtLabel: null,
    unavailable: false,
    ...overrides,
  };
}

function renderFriends(friends: FriendRowView[] = [friend()]) {
  return render(
    <FriendsView
      friends={friends}
      groups={[{ id: "group-1", name: "Close friends", memberCount: 2 }]}
      pendingCount={0}
      friendsError={false}
      groupsError={false}
      onCreateGroup={vi.fn()}
    />,
  );
}

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
});

beforeEach(() => {
  for (const action of Object.values(actions)) action.mockReset();
});

afterEach(() => {
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
});

describe("Friends recipient controls (Screen 9, FEAT-010)", () => {
  it("replaces the consent badge with a blocked badge and Unblock", () => {
    renderFriends([
      friend({
        block: { id: "block-1", createdAt: "2026-12-03T09:00:00.000Z" },
        blockedAtLabel: "Dec 3",
      }),
    ]);

    expect(screen.getByText("Blocked")).toBeInTheDocument();
    expect(screen.getByText("Dec 3")).toBeInTheDocument();
    expect(screen.queryByText("Persistent consent")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unblock" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Options for Mira Chen" })).toBeInTheDocument();
  });

  it("shows a friend who blocked the viewer as unavailable with no block label", () => {
    renderFriends([
      friend({
        consent: "none",
        consentLabel: "No shadow contact",
        consentDetail: "The friendship stays human. No shadow messages.",
        unavailable: true,
      }),
    ]);

    const list = screen.getByRole("region", { name: "Your friends" });
    expect(within(list).getByText("No shadow contact")).toBeInTheDocument();
    expect(screen.getByText("This contact is unavailable.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Unblock" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Options for Mira Chen" })).not.toBeInTheDocument();
  });

  it("blocks through the confirmation dialog", async () => {
    actions.blockFriendAction.mockResolvedValue({
      ok: true,
      block: {
        id: "block-1",
        userId: "me",
        blockedUserId: "them",
        createdAt: "2026-12-07T09:00:00.000Z",
      },
    });

    renderFriends();

    fireEvent.click(screen.getByRole("button", { name: "Options for Mira Chen" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Block" }));

    expect(screen.getByRole("heading", { name: "Block Mira Chen?" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Block" }));

    await waitFor(() =>
      expect(actions.blockFriendAction).toHaveBeenCalledWith({ blockedUserId: "them" }),
    );
    expect(await screen.findByText("You blocked Mira Chen.")).toBeInTheDocument();
  });

  it("keeps the block dialog open with an inline error when the write fails", async () => {
    actions.blockFriendAction.mockResolvedValue({ ok: false, code: "offline" });

    renderFriends();

    fireEvent.click(screen.getByRole("button", { name: "Options for Mira Chen" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Block" }));
    fireEvent.click(screen.getByRole("button", { name: "Block" }));

    expect(
      await screen.findByText("You're offline. Try again when you reconnect."),
    ).toBeInTheDocument();
    expect(document.querySelector("dialog[open]")).not.toBeNull();
    expect(screen.getByRole("heading", { name: "Block Mira Chen?" })).toBeInTheDocument();
  });

  it("unblocks from the row and announces the result", async () => {
    actions.unblockFriendAction.mockResolvedValue({ ok: true });

    renderFriends([
      friend({ block: { id: "block-1", createdAt: "2026-12-03T09:00:00.000Z" } }),
    ]);

    fireEvent.click(screen.getByRole("button", { name: "Unblock" }));

    await waitFor(() =>
      expect(actions.unblockFriendAction).toHaveBeenCalledWith({ blockId: "block-1" }),
    );
    expect(
      await screen.findByText(
        "You unblocked Mira Chen. Consent stays off until you grant it again.",
      ),
    ).toBeInTheDocument();
  });

  it("keeps the row blocked with an inline error when Unblock fails", async () => {
    actions.unblockFriendAction.mockResolvedValue({ ok: false, code: "unavailable" });

    renderFriends([
      friend({ block: { id: "block-1", createdAt: "2026-12-03T09:00:00.000Z" } }),
    ]);

    fireEvent.click(screen.getByRole("button", { name: "Unblock" }));

    expect(
      await screen.findByText("The unblock could not be saved. Try again."),
    ).toBeInTheDocument();
    expect(screen.getByText("Blocked")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unblock" })).toBeInTheDocument();
  });

  it("disables blocking while offline", () => {
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });

    renderFriends();

    fireEvent.click(screen.getByRole("button", { name: "Options for Mira Chen" }));

    expect(screen.getByRole("menuitem", { name: "Block" })).toBeDisabled();
  });
});

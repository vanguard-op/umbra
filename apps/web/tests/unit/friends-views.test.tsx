import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";

const decide = vi.hoisted(() => vi.fn());
const changeConsent = vi.hoisted(() => vi.fn());
const removeFriend = vi.hoisted(() => vi.fn());
const dispatch = vi.hoisted(() => vi.fn());

vi.mock("../../lib/telemetry", () => ({
  useTelemetry: () => ({
    dispatch,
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

vi.mock("../../app/(owner)/friends/actions", () => ({
  decideFriendshipAction: decide,
  createInviteAction: vi.fn(),
  updateFriendshipConsentAction: changeConsent,
  revokeFriendshipAction: removeFriend,
  blockFriendAction: vi.fn(),
  unblockFriendAction: vi.fn(),
}));

import {
  FriendsView,
  type FriendRowView,
} from "../../app/(owner)/friends/friends-view";
import { FriendRequestsView } from "../../app/(owner)/friends/requests/requests-view";

beforeAll(() => {
  // jsdom's dialog element does not implement the modal methods the primitive calls.
  HTMLDialogElement.prototype.showModal = function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
});

afterEach(() => {
  Object.defineProperty(navigator, "onLine", { configurable: true, value: true });
});

function friendRow(overrides: Partial<FriendRowView> = {}): FriendRowView {
  return {
    id: "f1",
    userId: "them",
    name: "Mira Chen",
    initials: "MC",
    consent: "one_time" as const,
    consentLabel: "One-time consent",
    consentDetail: "One conversation between shadows.",
    connectedLabel: "Connected Nov 20",
    canChangeConsent: true,
    ...overrides,
  };
}

function renderFriends(
  friends: ReturnType<typeof friendRow>[] = [friendRow()],
) {
  return render(
    <FriendsView
      friends={friends}
      groups={[{ id: "group-1", name: "Close friends", memberCount: 2 }]}
      pendingCount={2}
      friendsError={false}
      groupsError={false}
      onCreateGroup={vi.fn()}
    />,
  );
}

function openMenuFor(name: string) {
  fireEvent.click(screen.getByRole("button", { name: `Options for ${name}` }));
}

function openDialog(): HTMLElement {
  const open = Array.from(document.querySelectorAll("dialog")).find((dialog) =>
    dialog.hasAttribute("open"),
  );
  if (open === undefined) throw new Error("No dialog is open.");
  return open;
}

describe("FriendsView (Screen 9)", () => {
  it("puts the consent state beside each friend", () => {
    render(
      <FriendsView
        friends={[
          friendRow(),
          friendRow({
            id: "f2",
            name: "Sam Ortiz",
            initials: "SO",
            consent: "none",
            consentLabel: "No shadow contact",
            consentDetail: "The friendship stays human. No shadow messages.",
            connectedLabel: null,
            canChangeConsent: false,
          }),
        ]}
        groups={[{ id: "group-1", name: "Close friends", memberCount: 2 }]}
        pendingCount={2}
        friendsError={false}
        groupsError={false}
        onCreateGroup={vi.fn()}
      />,
    );

    const list = screen.getByRole("region", { name: "Your friends" });
    expect(within(list).getByText("One-time consent")).toBeInTheDocument();
    expect(within(list).getByText("No shadow contact")).toBeInTheDocument();
    expect(screen.getByText("Close friends")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Review 2 requests/ })).toHaveAttribute(
      "href",
      "/friends/requests",
    );
  });

  it("shows the declared empty friend illustration and invite action", () => {
    render(
      <FriendsView
        friends={[]}
        groups={[]}
        pendingCount={0}
        friendsError={false}
        groupsError={false}
        onCreateGroup={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("img", { name: "A blank contact card with an empty photo frame" }),
    ).toHaveAttribute("src", "/empty-friend.svg");
    expect(screen.getByRole("heading", { name: "No friends yet." })).toBeInTheDocument();
  });

  it("offers Change consent only to the owner who granted it", () => {
    renderFriends([
      friendRow(),
      friendRow({
        id: "f2",
        userId: "other",
        name: "Sam Ortiz",
        initials: "SO",
        canChangeConsent: false,
      }),
    ]);

    openMenuFor("Mira Chen");
    expect(screen.getByRole("menuitem", { name: "Change consent" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Remove friend" })).toBeInTheDocument();

    openMenuFor("Mira Chen");
    openMenuFor("Sam Ortiz");
    expect(screen.queryByRole("menuitem", { name: "Change consent" })).toBeNull();
    expect(screen.getByRole("menuitem", { name: "Remove friend" })).toBeInTheDocument();
  });

  it("lets a blocked row be unblocked first and offers no removal while blocked", () => {
    renderFriends([
      friendRow({
        block: { id: "block-1", createdAt: "2026-12-01T10:00:00.000Z" },
        blockedAtLabel: "Dec 1",
      }),
    ]);

    openMenuFor("Mira Chen");

    expect(screen.getByRole("menuitem", { name: "Unblock" })).toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: "Remove friend" })).toBeNull();
    expect(screen.queryByRole("menuitem", { name: "Change consent" })).toBeNull();
  });

  it("changes the consent scope through the sheet and states that none closes the thread", async () => {
    changeConsent.mockResolvedValue({
      ok: true,
      friendship: {
        id: "f1",
        requesterId: "them",
        addresseeId: "me",
        status: "accepted",
        shadowConsent: "none",
        createdAt: "2026-10-01T10:00:00.000Z",
      },
    });
    renderFriends();

    openMenuFor("Mira Chen");
    fireEvent.click(screen.getByRole("menuitem", { name: "Change consent" }));

    const sheet = openDialog();
    expect(
      within(sheet).getByRole("heading", { name: "Shadow contact with Mira Chen" }),
    ).toBeInTheDocument();
    expect(within(sheet).getByRole("radio", { name: /Just this once/ })).toBeChecked();
    expect(
      within(sheet).getByText(/Any open conversation closes and becomes read-only/),
    ).toBeInTheDocument();

    fireEvent.click(within(sheet).getByRole("radio", { name: /No shadow contact/ }));
    fireEvent.click(within(sheet).getByRole("button", { name: "Save consent" }));

    await waitFor(() =>
      expect(changeConsent).toHaveBeenCalledWith({
        friendshipId: "f1",
        shadowConsent: "none",
      }),
    );
    expect(
      await screen.findByText("Shadow contact is off. Open conversations are read-only now."),
    ).toBeInTheDocument();
  });

  it("keeps the sheet open with the previous scope when the consent write fails", async () => {
    changeConsent.mockResolvedValue({ ok: false, code: "error" });
    renderFriends();

    openMenuFor("Mira Chen");
    fireEvent.click(screen.getByRole("menuitem", { name: "Change consent" }));
    const sheet = openDialog();
    fireEvent.click(within(sheet).getByRole("radio", { name: /Until I withdraw/ }));
    fireEvent.click(within(sheet).getByRole("button", { name: "Save consent" }));

    expect(
      await within(openDialog()).findByText("The consent did not save. Nothing changed."),
    ).toBeInTheDocument();
    expect(within(openDialog()).getByRole("radio", { name: /Until I withdraw/ })).toBeChecked();
  });

  it("confirms removal, calls DELETE, and emits EVT-037", async () => {
    removeFriend.mockResolvedValue({ ok: true });
    renderFriends();

    openMenuFor("Mira Chen");
    fireEvent.click(screen.getByRole("menuitem", { name: "Remove friend" }));

    const dialog = openDialog();
    expect(
      within(dialog).getByRole("heading", { name: "Remove Mira Chen?" }),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/They are not told you removed them\./)).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Remove friend" }));

    await waitFor(() =>
      expect(removeFriend).toHaveBeenCalledWith({ friendshipId: "f1" }),
    );
    expect(dispatch).toHaveBeenCalledWith("friendship_revoked", {});
    expect(
      await screen.findByText("You removed Mira Chen. Your conversations are read-only."),
    ).toBeInTheDocument();
  });
});

describe("FriendRequestsView (Screen 10)", () => {
  const incoming = [{ friendshipId: "fr-1", name: "Mira Chen", initials: "MC" }];
  const outgoing = [{ friendshipId: "fr-2", name: "Sam Ortiz", initials: "SO" }];

  it("selects one-time consent by default and sends the chosen scope", async () => {
    decide.mockResolvedValue({ ok: true });
    render(
      <FriendRequestsView incoming={incoming} outgoing={outgoing} loadError={false} />,
    );

    expect(screen.getByRole("radio", { name: /Just this once/ })).toBeChecked();
    expect(
      screen.getByRole("button", { name: "Accept with one conversation" }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("radio", { name: /Until I withdraw/ }));
    expect(
      screen.getByRole("button", { name: "Accept with ongoing contact" }),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Accept with ongoing contact" }));

    await waitFor(() =>
      expect(decide).toHaveBeenCalledWith({
        friendshipId: "fr-1",
        accept: true,
        shadowConsent: "persistent",
      }),
    );
    expect(await screen.findByText("You're connected.")).toBeInTheDocument();
    expect(screen.getByText("Waiting for Sam Ortiz.")).toBeInTheDocument();
  });

  it("opens the consent details sheet and keeps a waiting request quiet", () => {
    render(
      <FriendRequestsView incoming={incoming} outgoing={outgoing} loadError={false} />,
    );

    fireEvent.click(screen.getByRole("button", { name: "What this allows" }));

    const dialog = document.querySelector("dialog");
    expect(dialog?.hasAttribute("open")).toBe(true);
    expect(screen.getByRole("heading", { name: "What it may ask about" })).toBeInTheDocument();
    expect(screen.getByText("Waiting for Sam Ortiz.")).toBeInTheDocument();
  });

  it("disables the decision while offline and names the reason", () => {
    Object.defineProperty(navigator, "onLine", { configurable: true, value: false });
    render(
      <FriendRequestsView incoming={incoming} outgoing={outgoing} loadError={false} />,
    );

    expect(
      screen.getByRole("button", { name: "Accept with one conversation" }),
    ).toBeDisabled();
    expect(screen.getByText("You're offline", { selector: "p" })).toBeInTheDocument();
  });

  it("shows the calm empty state when no request is waiting", () => {
    render(<FriendRequestsView incoming={[]} outgoing={[]} loadError={false} />);

    expect(screen.getByRole("heading", { name: "No requests waiting." })).toBeInTheDocument();
    const backLinks = screen.getAllByRole("link", { name: "Back to friends" });
    expect(backLinks.some((link) => link.getAttribute("href") === "/friends")).toBe(true);
  });
});

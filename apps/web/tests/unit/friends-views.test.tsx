import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";

const decide = vi.hoisted(() => vi.fn());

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
}));

import { FriendsView } from "../../app/(owner)/friends/friends-view";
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

describe("FriendsView (Screen 9)", () => {
  it("puts the consent state beside each friend", () => {
    render(
      <FriendsView
        friends={[
          {
            id: "f1",
            name: "Mira Chen",
            initials: "MC",
            consent: "one_time",
            consentLabel: "One-time consent",
            consentDetail: "One conversation between shadows.",
            connectedLabel: "Connected Nov 20",
          },
          {
            id: "f2",
            name: "Sam Ortiz",
            initials: "SO",
            consent: "none",
            consentLabel: "No shadow contact",
            consentDetail: "The friendship stays human. No shadow messages.",
            connectedLabel: null,
          },
        ]}
        groups={["Close friends"]}
        pendingCount={2}
        friendsError={false}
        groupsError={false}
      />,
    );

    expect(screen.getByText("One-time consent")).toBeInTheDocument();
    expect(screen.getByText("No shadow contact")).toBeInTheDocument();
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
      />,
    );

    expect(
      screen.getByRole("img", { name: "A blank contact card with an empty photo frame" }),
    ).toHaveAttribute("src", "/empty-friend.svg");
    expect(screen.getByRole("heading", { name: "No friends yet." })).toBeInTheDocument();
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

import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { FriendsSkeleton, FriendsView } from "../../app/(owner)/friends/friends-view";
import type { FriendsViewProps } from "../../app/(owner)/friends/friends-view";
import { friendshipItem } from "./friends-fixtures";

function renderFriends(overrides: Partial<FriendsViewProps> = {}) {
  return render(
    <FriendsView
      accepted={[]}
      groups={[]}
      pendingCount={0}
      friendsError={false}
      groupsError={false}
      {...overrides}
    />,
  );
}

afterEach(() => {
  Object.defineProperty(window.navigator, "onLine", {
    configurable: true,
    value: true,
  });
});

describe("FriendsView", () => {
  it("puts the consent scope beside each friend", () => {
    renderFriends({
      accepted: [
        friendshipItem("friendship-1", {
          name: "Mira Chen",
          shadowConsent: "persistent",
        }),
        friendshipItem("friendship-2", {
          name: "Ravi Menon",
          shadowConsent: "none",
        }),
      ],
      pendingCount: 2,
    });

    expect(screen.getByRole("heading", { level: 1, name: "Friends" })).toBeVisible();
    expect(screen.getByText("Mira Chen")).toBeVisible();
    expect(screen.getByText("Persistent consent")).toBeVisible();
    expect(screen.getByText("Ravi Menon")).toBeVisible();
    expect(screen.getByText("No shadow contact")).toBeVisible();
    expect(screen.getByText("2 requests pending")).toBeVisible();
  });

  it("shows the declared empty state with the empty-contact illustration and invite action", () => {
    renderFriends();

    expect(screen.getByRole("heading", { level: 2, name: "No friends yet." })).toBeVisible();
    expect(
      screen.getByAltText("A blank contact card with an empty photo frame"),
    ).toBeVisible();
    const invites = screen.getAllByRole("link", { name: "Invite a friend" });
    expect(invites).toHaveLength(2);
    for (const invite of invites) {
      expect(invite).toHaveAttribute("href", "/friends/invite");
    }
    expect(screen.queryByText("Your friends")).toBeNull();
  });

  it("keeps groups usable when the friend list fails and offers an inline retry", () => {
    renderFriends({
      friendsError: true,
      groups: [
        {
          id: "group-1",
          ownerId: "me",
          name: "Close friends",
          createdAt: "2026-11-01T10:00:00.000Z",
        },
      ],
    });

    expect(screen.getByRole("alert")).toHaveTextContent("Your friends could not load.");
    expect(screen.getByText("Close friends")).toBeVisible();
    expect(screen.getByRole("link", { name: "Try again" })).toHaveAttribute(
      "href",
      "/friends",
    );
  });

  it("reports the offline state while keeping the loaded list visible", () => {
    Object.defineProperty(window.navigator, "onLine", {
      configurable: true,
      value: false,
    });

    renderFriends({ accepted: [friendshipItem("friendship-1")] });

    expect(screen.getByRole("status")).toHaveTextContent("You're offline");
    expect(screen.getByText("Mira Chen")).toBeVisible();
  });

  it("renders the loading skeleton with badge placeholders", () => {
    render(<FriendsSkeleton />);

    expect(screen.getByRole("status")).toHaveTextContent("Loading your friends");
    expect(screen.getAllByTestId("friend-skeleton-row")).toHaveLength(3);
  });
});

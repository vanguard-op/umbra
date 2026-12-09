import { describe, expect, it } from "vitest";

import { groupMemberViews } from "../../app/(owner)/friends/group-members";
import { friendshipItem } from "./friends-fixtures";

function membership(id: string, userId: string) {
  return {
    id,
    groupId: "group-1",
    userId,
    addedAt: "2026-11-20T10:00:00.000Z",
  };
}

describe("Group member views (Screen 26; FEAT-005)", () => {
  it("names a member whose friendship is still accepted", () => {
    const views = groupMemberViews(
      [membership("member-1", "them")],
      [friendshipItem("friend-1", { status: "accepted", name: "Mira Chen" })],
    );

    expect(views).toEqual([
      { userId: "them", name: "Mira Chen", connected: true },
    ]);
  });

  it("withholds the name once the friendship is no longer accepted", () => {
    const views = groupMemberViews(
      [membership("member-1", "them")],
      [friendshipItem("friend-1", { status: "revoked", name: "Sam Ortiz" })],
    );

    expect(views).toEqual([
      { userId: "them", name: null, connected: false },
    ]);
  });

  it("withholds the name when no friendship row names the member", () => {
    const views = groupMemberViews([membership("member-1", "gone")], []);

    expect(views).toEqual([
      { userId: "gone", name: null, connected: false },
    ]);
  });

  it("keeps the membership order the group read returned", () => {
    const views = groupMemberViews(
      [membership("member-1", "them"), membership("member-2", "gone")],
      [
        friendshipItem("friend-1", { status: "accepted", name: "Mira Chen" }),
        friendshipItem("friend-2", {
          status: "accepted",
          counterpartId: "gone",
          name: "Sam Ortiz",
        }),
      ],
    );

    expect(views.map((view) => view.userId)).toEqual(["them", "gone"]);
  });
});

import type { components } from "../../../lib/api/schema";

type FriendGroupMember = components["schemas"]["FriendGroupMember"];
type FriendshipListItem = components["schemas"]["FriendshipListItem"];

/**
 * One membership joined to the friendship that names its person and states their connection
 * (Screen 26 Member row and Member state; FEAT-005).
 *
 * A membership outlives the friendship that added it. The name is present only while that
 * friendship is still accepted, so the editor never exposes a former friend's name or account
 * identifier in place of a connection it no longer has.
 */
export interface GroupMemberView {
  readonly userId: string;
  /** The display name while the friendship is accepted; null once it is not. */
  readonly name: string | null;
  /** True while the friendship is still accepted; false marks the member not connected. */
  readonly connected: boolean;
}

/**
 * Joins the group's memberships to the owner's friendships. A member with no friendship row, or one
 * whose friendship is no longer accepted, keeps the membership and reports no name (FEAT-005).
 */
export function groupMemberViews(
  members: readonly FriendGroupMember[],
  friendships: readonly FriendshipListItem[],
): GroupMemberView[] {
  const byCounterpart = new Map(
    friendships.map((item) => [item.counterpart.id, item]),
  );

  return members.map((member) => {
    const friendship = byCounterpart.get(member.userId);
    if (friendship === undefined || friendship.friendship.status !== "accepted") {
      return { userId: member.userId, name: null, connected: false };
    }
    return {
      userId: member.userId,
      name: friendship.counterpart.displayName,
      connected: true,
    };
  });
}

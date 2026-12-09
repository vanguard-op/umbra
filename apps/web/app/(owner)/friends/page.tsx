import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { friendsCopy } from "./copy";
import { formatDate, initials } from "./format";
import { FriendsView, type FriendRowView } from "./friends-view";

export const metadata: Metadata = {
  title: friendsCopy.title,
};

/**
 * Screen 9, Friends. Accepted friendships carry the consent scope; pending requests only set the
 * count on the requests link, where the decision itself is made.
 */
export default async function FriendsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, accepted, blockedFriendships, pending, groups, blocks] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "blocked", limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "pending", limit: 100 } }),
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
    api.client.call("listBlocks", { query: { limit: 100 } }),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const currentUserId = user.ok ? user.data.id : "";

  // A block the viewer placed is readable from the Block entity; without one, a blocked friendship
  // means the other person blocked the viewer, which the row shows as unavailable (FEAT-010).
  const ownBlocks = blocks.ok
    ? new Map(blocks.data.items.map((item) => [item.blockedUserId, item]))
    : new Map();

  const contacts = accepted.ok
    ? [...accepted.data.items, ...(blockedFriendships.ok ? blockedFriendships.data.items : [])]
    : [];
  const seen = new Set<string>();

  const rows: FriendRowView[] = contacts
    .filter((item) => {
      if (seen.has(item.friendship.id)) return false;
      seen.add(item.friendship.id);
      return true;
    })
    .map((item) => {
      const ownBlock = ownBlocks.get(item.counterpart.id) ?? null;
      return {
        id: item.friendship.id,
        userId: item.counterpart.id,
        name: item.counterpart.displayName,
        initials: initials(item.counterpart.displayName),
        consent: item.friendship.shadowConsent,
        consentLabel: friendsCopy.consent[item.friendship.shadowConsent],
        consentDetail: friendsCopy.consentDetail[item.friendship.shadowConsent],
        // Only the addressee granted consent, so only they see the change action (FEAT-003).
        canChangeConsent:
          item.friendship.addresseeId === currentUserId &&
          item.friendship.status === "accepted",
        connectedLabel:
          item.friendship.respondedAt === undefined
            ? null
            : friendsCopy.connectedSince(
                formatDate(item.friendship.respondedAt, locale),
              ),
        block:
          ownBlock === null
            ? null
            : { id: ownBlock.id, createdAt: ownBlock.createdAt },
        blockedAtLabel:
          ownBlock === null ? null : formatDate(ownBlock.createdAt, locale),
        unavailable: ownBlock === null && item.friendship.status === "blocked",
      };
    });

  const pendingCount = pending.ok
    ? pending.data.items.filter(
        (item) =>
          item.friendship.status === "pending" &&
          item.friendship.addresseeId === currentUserId,
      ).length
    : 0;

  return (
    <FriendsView
      friends={rows}
      groups={groups.ok ? groups.data.items.map((group) => group.name) : []}
      pendingCount={pendingCount}
      friendsError={!accepted.ok}
      groupsError={!groups.ok}
    />
  );
}

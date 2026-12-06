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

  const [user, accepted, pending, groups] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "pending", limit: 100 } }),
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const currentUserId = user.ok ? user.data.id : "";

  const rows: FriendRowView[] = accepted.ok
    ? accepted.data.items.map((item) => ({
        id: item.friendship.id,
        name: item.counterpart.displayName,
        initials: initials(item.counterpart.displayName),
        consent: item.friendship.shadowConsent,
        consentLabel: friendsCopy.consent[item.friendship.shadowConsent],
        consentDetail: friendsCopy.consentDetail[item.friendship.shadowConsent],
        connectedLabel:
          item.friendship.respondedAt === undefined
            ? null
            : friendsCopy.connectedSince(
                formatDate(item.friendship.respondedAt, locale),
              ),
      }))
    : [];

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

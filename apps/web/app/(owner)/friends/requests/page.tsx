import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { requestsCopy } from "../copy";
import { initials } from "../format";
import {
  FriendRequestsView,
  type OutgoingItemView,
  type RequestItemView,
} from "./requests-view";

export const metadata: Metadata = {
  title: requestsCopy.title,
};

/**
 * Screen 10, Friend Requests. Only the addressee may decide, so incoming and outgoing requests are
 * separated by the session's user id; a pending request the owner sent stays a quiet waiting row.
 */
export default async function FriendRequestsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, pending] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listFriendships", { query: { status: "pending", limit: 100 } }),
  ]);

  const currentUserId = user.ok ? user.data.id : "";
  const incoming: RequestItemView[] = [];
  const outgoing: OutgoingItemView[] = [];

  if (pending.ok && user.ok) {
    for (const item of pending.data.items) {
      if (item.friendship.status !== "pending") continue;
      const row = {
        friendshipId: item.friendship.id,
        name: item.counterpart.displayName,
        initials: initials(item.counterpart.displayName),
      };
      if (item.friendship.addresseeId === currentUserId) {
        incoming.push(row);
      } else {
        outgoing.push(row);
      }
    }
  }

  return (
    <FriendRequestsView
      incoming={incoming}
      outgoing={outgoing}
      loadError={!pending.ok || !user.ok}
    />
  );
}

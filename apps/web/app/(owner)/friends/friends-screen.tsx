import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { FriendsView } from "./friends-view";

/**
 * Loads Screen 9 through C-001. Friends and groups are independent reads so a failed group section
 * leaves the friend list usable (Screen 9 → States). The pending read only supplies the requests
 * link count; it never blocks the list.
 */
export async function FriendsScreen() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [accepted, pending, groups] = await Promise.all([
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "pending", limit: 100 } }),
    api.client.call("listFriendGroups", { query: { limit: 100 } }),
  ]);

  return (
    <FriendsView
      accepted={accepted.ok ? accepted.data.items : []}
      groups={groups.ok ? groups.data.items : []}
      pendingCount={pending.ok ? pending.data.items.length : 0}
      friendsError={!accepted.ok}
      groupsError={!groups.ok}
    />
  );
}

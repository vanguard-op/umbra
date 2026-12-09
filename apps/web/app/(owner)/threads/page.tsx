import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { conversationsCopy } from "../home/copy";
import { ConversationsView } from "../home/conversations-view";
import {
  conversationThreads,
  revokedCounterparts,
  threadRowFor,
} from "../home/format";

export const metadata: Metadata = {
  title: conversationsCopy.title,
};

/**
 * Screen 7, Conversations. The list read and the owner's locale arrive together; the client view
 * owns only the search, the filter, and the connection notice.
 */
export default async function ConversationsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, threads, friendships] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listThreads", { query: { limit: 100 } }),
    api.client.call("listFriendships", { query: { limit: 100 } }),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const viewerId = user.ok ? user.data.id : undefined;
  // The revocation lives on the friendship; the row reads a former thread as closed (Screen 7).
  const revoked = friendships.ok
    ? revokedCounterparts(friendships.data.items)
    : new Set<string>();
  const rows = threads.ok
    ? conversationThreads(threads.data.items).map((item) =>
        threadRowFor(item, now, locale, viewerId, {
          ended:
            item.thread.kind === "shadow_shadow" &&
            item.counterpart !== undefined &&
            revoked.has(item.counterpart.id),
        }),
      )
    : [];

  return <ConversationsView rows={rows} loadError={!threads.ok} />;
}

import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { conversationsCopy } from "../home/copy";
import { ConversationsView } from "../home/conversations-view";
import { conversationThreads, threadRowFor } from "../home/format";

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
  const [user, threads] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listThreads", { query: { limit: 100 } }),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const viewerId = user.ok ? user.data.id : undefined;
  const rows = threads.ok
    ? conversationThreads(threads.data.items).map((item) =>
        threadRowFor(item, now, locale, viewerId),
      )
    : [];

  return <ConversationsView rows={rows} loadError={!threads.ok} />;
}

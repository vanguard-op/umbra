import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import {
  ConversationsView,
  type ConversationsTab,
} from "./conversations-view";

export type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function single(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function parseTab(value: string | undefined): ConversationsTab {
  return value === "waiting" || value === "closed" ? value : "active";
}

/**
 * Loads Screen 7 through C-001. Search text, the filter tab, and the cursor are URL state, so a
 * filtered list survives reload and a tab switch does not stack history.
 */
export async function ConversationsScreen({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const tab = parseTab(single(params.tab));
  const query = single(params.q)?.trim() ?? "";
  const cursor = single(params.cursor);

  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [user, list] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listThreads", {
      query: {
        limit: 100,
        ...(tab === "waiting" ? { waitingForOwner: true } : { status: tab }),
        ...(query.length === 0 ? {} : { q: query }),
        ...(cursor === undefined || cursor.length === 0 ? {} : { cursor }),
      },
    }),
  ]);

  return (
    <ConversationsView
      threads={list.ok ? list.data.items : []}
      error={!list.ok}
      query={query}
      tab={tab}
      nextCursor={list.ok ? list.data.nextCursor : null}
      locale={user.ok ? user.data.locale : undefined}
      now={new Date()}
    />
  );
}

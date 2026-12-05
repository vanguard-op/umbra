import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../../lib/api/server";

import { MemoryView } from "./memory-view";

export const metadata: Metadata = {
  title: "Shadow memory — Umbra",
};

/**
 * Screen 17: read, correct, add, and delete what the shadow remembers.
 *
 * The memory page reads one page of memories (the screen declares no paging state) and the owner's
 * locale and zone for the updated timestamps.
 */
export default async function MemoryPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [memories, user] = await Promise.all([
    api.client.call("listShadowMemories", { query: { limit: 100 } }),
    api.client.call("getCurrentUser"),
  ]);

  return (
    <MemoryView
      memories={memories.ok ? memories.data.items : []}
      failed={!memories.ok}
      locale={user.ok ? (user.data.locale ?? "en-US") : "en-US"}
      timeZone={user.ok ? (user.data.timeZone ?? "Etc/UTC") : "Etc/UTC"}
    />
  );
}

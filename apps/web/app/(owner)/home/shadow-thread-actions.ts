"use server";

/**
 * Opens the owner-shadow conversation from Home (C-001 `createThread`, Screen 6 → Your shadow
 * card, Flow 7 step 2).
 *
 * The read comes first so an existing conversation is opened rather than created again; a
 * `409` from a concurrent open is recovered by reading the thread back. The owner's own thread
 * list is authoritative for which conversation to open.
 */
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";
import type { components } from "../../../lib/api/schema";

import { homeCopy } from "./copy";

type ThreadListItem = components["schemas"]["ThreadListItem"];

export interface ShadowStartState {
  readonly status: "idle" | "failed";
  readonly message: string;
}

function newestOwnerShadow(items: readonly ThreadListItem[]): ThreadListItem | undefined {
  return [...items]
    .filter(
      (item) =>
        item.thread.kind === "owner_shadow" && item.thread.status !== "closed",
    )
    .sort(
      (first, second) =>
        Date.parse(second.thread.lastMessageAt) -
        Date.parse(first.thread.lastMessageAt),
    )[0];
}

/**
 * Creates the owner-shadow thread on first use and opens it. A failure returns copy the card shows
 * beside the button; success leaves the route through `redirect`, so nothing is rendered twice.
 */
export async function openOwnerShadowThread(): Promise<ShadowStartState> {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const listed = await api.client.call("listThreads", {
    query: { kind: "owner_shadow", limit: 100 },
  });
  if (listed.ok) {
    const existing = newestOwnerShadow(listed.data.items);
    if (existing !== undefined) redirect(`/threads/${existing.thread.id}?focus=intent`);
  }

  const created = await api.client.call("createThread", {
    body: { kind: "owner_shadow" },
  });
  if (created.ok) redirect(`/threads/${created.data.thread.id}?focus=intent`);

  if (created.failure.code === "unauthenticated") redirect("/welcome");

  // A concurrent open wins the race; the list read finds the thread that now exists.
  if (created.failure.code === "conflict") {
    const retry = await api.client.call("listThreads", {
      query: { kind: "owner_shadow", limit: 100 },
    });
    if (retry.ok) {
      const existing = newestOwnerShadow(retry.data.items);
      if (existing !== undefined) redirect(`/threads/${existing.thread.id}?focus=intent`);
    }
  }

  return { status: "failed", message: homeCopy.shadow.startError };
}

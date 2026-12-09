import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { getSessionApi } from "../../../lib/api/server";

import { conversationsCopy, homeCopy } from "../home/copy";
import { ConversationsView } from "../home/conversations-view";
import {
  conversationThreads,
  ownerShadowThread,
  revokedCounterparts,
  shadowRowFor,
  threadRowFor,
} from "../home/format";
import { openOwnerShadowThread } from "../home/shadow-thread-actions";
import { proposalViews } from "./[threadId]/thread-proposals-model";

export const metadata: Metadata = {
  title: conversationsCopy.title,
};

/**
 * Screen 7, Conversations. The pinned shadow row carries what waits on the owner — a reply, a
 * spawned thread's approval, or a thread proposal — and the friend threads follow under With
 * friends (FEAT-004, Flow 12). The proposal read comes from the shadow conversation itself
 * because the contract projects proposals there.
 */
export default async function ConversationsPage() {
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, threads, friendships, shadow] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("listThreads", { query: { limit: 100 } }),
    api.client.call("listFriendships", { query: { limit: 100 } }),
    api.client.call("getCurrentShadow"),
  ]);

  const locale = user.ok ? user.data.locale : "en-US";
  const viewerId = user.ok ? user.data.id : undefined;
  const items = threads.ok ? threads.data.items : [];

  const shadowThread = ownerShadowThread(items);
  const shadowThreadDetail =
    shadowThread === undefined
      ? null
      : await api.client.call("getThread", {
          path: { threadId: shadowThread.thread.id },
        });
  const proposalCards =
    shadowThreadDetail !== null && shadowThreadDetail.ok
      ? proposalViews(shadowThreadDetail.data.proposals)
      : [];
  const waitingProposal = proposalCards.find(
    (proposal) => !proposal.confirmed && !proposal.cancelled,
  );
  // A friend thread a confirmed proposal opened reads as spawned in the With friends list.
  const spawnedThreadIds = new Set(
    proposalCards.flatMap((proposal) =>
      proposal.spawned === null ? [] : [proposal.spawned.id],
    ),
  );
  const shadowName = shadow.ok ? shadow.data.name : homeCopy.shadow.fallbackName;

  // A pending approval on a friend thread is the spawned thread's decision waiting on the owner.
  const approvalFriend =
    items.find(
      (item) =>
        item.thread.kind !== "owner_shadow" && item.waitingForOwner,
    )?.counterpart?.displayName ?? null;

  const shadowRow = shadowRowFor({
    shadowName,
    shadowError: !shadow.ok,
    thread: shadowThread,
    shadowReplyWaiting:
      shadowThread?.lastMessage?.message.senderType === "shadow",
    proposedFriend: waitingProposal?.recipientName ?? null,
    approvalFriend,
    now,
    locale,
  });

  // The revocation lives on the friendship; the row reads a former thread as closed (Screen 7).
  const revoked = friendships.ok
    ? revokedCounterparts(friendships.data.items)
    : new Set<string>();
  const rows = conversationThreads(
    items.filter((item) => item.thread.kind !== "owner_shadow"),
  ).map((item) =>
    threadRowFor(item, now, locale, viewerId, {
      ended:
        item.thread.kind === "shadow_shadow" &&
        item.counterpart !== undefined &&
        revoked.has(item.counterpart.id),
      ...(spawnedThreadIds.has(item.thread.id)
        ? { spawnedLabel: conversationsCopy.rows.spawned(shadowName) }
        : {}),
    }),
  );

  return (
    <ConversationsView
      rows={rows}
      shadow={shadowRow}
      onTalkToShadow={openOwnerShadowThread}
      loadError={!threads.ok}
    />
  );
}

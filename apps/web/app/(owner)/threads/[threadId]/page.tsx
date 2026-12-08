import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert, ButtonLink } from "../../../../components/primitives";
import { getSessionApi } from "../../../../lib/api/server";

import { RetryButton } from "../../home/notices";
import { pendingApprovals } from "../../home/format";
import { memoryKindLabel } from "../../settings/format";
import { ThreadScreen } from "./thread-screen";
import { threadCopy } from "./thread-copy";
import { formatMessageTime } from "./thread-format";
import type { MemoryProposalItem } from "./thread-memory-model";
import { memoryNoticeFor, proposalsForThread } from "./thread-memory-model";
import { readThreadHistory } from "./thread-projection";

export const metadata: Metadata = {
  title: threadCopy.header.screenTitle,
};

interface ThreadPageProps {
  readonly params: Promise<{ threadId: string }>;
}

function ThreadUnavailable() {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-4">
      <h1 className="text-heading-1 text-text-primary">{threadCopy.error.notFoundTitle}</h1>
      <p className="text-body text-text-secondary">{threadCopy.error.notFoundBody}</p>
      <div>
        <ButtonLink variant="outline" href="/threads">
          {threadCopy.error.back}
        </ButtonLink>
      </div>
    </div>
  );
}

/**
 * Screen 8, Thread. The thread, its message history, its pending approval, and the friendship that
 * controls consent are read together; a failed side read composes its own inline state instead of
 * hiding the conversation.
 */
export default async function ThreadPage({ params }: ThreadPageProps) {
  const { threadId } = await params;
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, thread, messages, approvals, friendships, reports, blocks] =
    await Promise.all([
      api.client.call("getCurrentUser"),
      api.client.call("getThread", { path: { threadId } }),
      api.client.call("listMessages", { path: { threadId }, query: { limit: 100 } }),
      api.client.call("listApprovals", { query: { status: "pending", limit: 100 } }),
      api.client.call("listFriendships", { query: { limit: 100 } }),
      api.client.call("listReports", { query: { limit: 100 } }),
      api.client.call("listBlocks", { query: { limit: 100 } }),
    ]);

  if (!thread.ok) {
    if (thread.failure.code === "not_found" || thread.failure.code === "forbidden") {
      return <ThreadUnavailable />;
    }
    return (
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4">
        <h1 className="text-heading-1 text-text-primary">{threadCopy.error.title}</h1>
        <Alert
          tone="error"
          title={threadCopy.error.title}
          action={<RetryButton label={threadCopy.error.retry} />}
        >
          {threadCopy.error.body}
        </Alert>
        <div>
          <ButtonLink variant="outline" href="/threads">
            {threadCopy.error.back}
          </ButtonLink>
        </div>
      </div>
    );
  }

  const detail = thread.data;
  const history = messages.ok
    ? readThreadHistory(messages.data.items)
    : { messages: [], heldMessages: [] };

  const ownerParticipant = detail.participants.find(
    (participant) => participant.role === "owner",
  );
  const currentUserId = user.ok ? user.data.id : (ownerParticipant?.userId ?? "");
  const counterpart =
    detail.thread.kind === "owner_shadow"
      ? undefined
      : detail.users.find((candidate) => candidate.id !== currentUserId);

  let friendship: { id: string; shadowConsent: "none" | "one_time" | "persistent" } | null =
    null;
  const counterpartFriendship =
    friendships.ok && counterpart !== undefined
      ? friendships.data.items.find((item) => item.counterpart.id === counterpart.id)
      : undefined;
  if (counterpartFriendship !== undefined) {
    friendship = {
      id: counterpartFriendship.friendship.id,
      shadowConsent: counterpartFriendship.friendship.shadowConsent,
    };
  }

  // The viewer's own block closes the contact for them; without one, a blocked friendship means the
  // other person blocked the viewer, which reads as unavailable with no block label (FEAT-010).
  const block =
    blocks.ok && counterpart !== undefined
      ? (blocks.data.items.find((item) => item.blockedUserId === counterpart.id) ?? null)
      : null;
  const contactUnavailable =
    counterpart !== undefined &&
    block === null &&
    counterpartFriendship?.friendship.status === "blocked";

  const latestReport = reports.ok
    ? ([...reports.data.items]
        .filter((item) => item.threadId === threadId)
        .sort((first, second) => Date.parse(second.createdAt) - Date.parse(first.createdAt))[0] ??
      null)
    : null;

  const waiting = approvals.ok ? pendingApprovals(approvals.data.items, now) : [];
  const approval =
    waiting.find((item) => item.action.threadId === threadId) ?? null;

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "UTC";
  const historyMessages = messages.ok ? history.messages : [];
  // Only the owner-shadow conversation teaches the shadow, so only it reads memories; the memory
  // content never leaves the owner-scoped read for any other thread (FEAT-002, Screen 8). The
  // whole list is read so a confirmed or dismissed statement is not mistaken for one never saved.
  const memories =
    detail.thread.kind === "owner_shadow"
      ? await api.client.call("listShadowMemories", { query: { limit: 100 } })
      : null;
  const allMemories = memories !== null && memories.ok ? memories.data.items : [];
  const proposals = proposalsForThread(allMemories, threadId);
  const proposalItems: MemoryProposalItem[] = proposals.map((memory) => {
    const source = historyMessages.find(
      (candidate) => candidate.id === memory.sourceMessageId,
    );
    return {
      id: memory.id,
      kindLabel: memoryKindLabel(memory.kind),
      content: memory.content,
      sourceLabel:
        source === undefined
          ? null
          : formatMessageTime(source.createdAt, locale, timeZone),
    };
  });
  // C-001 carries no extraction outcome on Message; the screen's two reply fallbacks read from
  // what the client can observe: no proposal for the latest statement, or an unavailable memory
  // read (thread-memory-model.ts documents the rule).
  const memoryNotice = memoryNoticeFor({
    isOwnerShadow: detail.thread.kind === "owner_shadow",
    messages: historyMessages,
    memories: allMemories,
    memoryUnavailable:
      memories !== null &&
      !memories.ok &&
      (memories.failure.code === "unavailable" ||
        memories.failure.code === "server_error"),
  });

  return (
    <ThreadScreen
      thread={detail}
      messages={history.messages}
      heldMessages={history.heldMessages}
      approval={approval}
      friendship={friendship}
      report={latestReport}
      reportsError={!reports.ok}
      block={block}
      contactUnavailable={contactUnavailable}
      currentUserId={currentUserId}
      locale={locale}
      timeZone={timeZone}
      initialNow={now.toISOString()}
      proposals={proposalItems}
      memoryNotice={memoryNotice}
      messagesError={!messages.ok}
      approvalsError={!approvals.ok}
      friendshipError={!friendships.ok && counterpart !== undefined}
    />
  );
}

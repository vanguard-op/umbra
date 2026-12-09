import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert, ButtonLink } from "../../../../components/primitives";
import { getSessionApi } from "../../../../lib/api/server";
import { voiceFrom } from "../../../../lib/voice/model";

import { RetryButton } from "../../home/notices";
import { pendingApprovals } from "../../home/format";
import { memoryKindLabel } from "../../settings/format";
import { ThreadScreen } from "./thread-screen";
import { threadCopy } from "./thread-copy";
import { formatMessageTime } from "./thread-format";
import type { MemoryProposalItem } from "./thread-memory-model";
import { memoryRegionFor } from "./thread-memory-model";
import {
  proposalViews,
  spawnedApprovalViews,
} from "./thread-proposals-model";
import { readThreadHistory } from "./thread-projection";
import type { ThreadFriendship, ThreadVoice } from "./thread-types";

export const metadata: Metadata = {
  title: threadCopy.header.screenTitle,
};

interface ThreadPageProps {
  readonly params: Promise<{ threadId: string }>;
  /** `focus=intent` opens the owner-shadow conversation at its intent composer (Screen 8). */
  readonly searchParams: Promise<{ focus?: string }>;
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
export default async function ThreadPage({ params, searchParams }: ThreadPageProps) {
  const { threadId } = await params;
  const { focus } = await searchParams;
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const now = new Date();
  const [user, shadow, thread, messages, approvals, friendships, reports, blocks] =
    await Promise.all([
      api.client.call("getCurrentUser"),
      api.client.call("getCurrentShadow"),
      api.client.call("getThread", { path: { threadId } }),
      api.client.call("listMessages", { path: { threadId }, query: { limit: 100 } }),
      api.client.call("listApprovals", { query: { limit: 100 } }),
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

  let friendship: ThreadFriendship | null = null;
  const counterpartFriendship =
    friendships.ok && counterpart !== undefined
      ? friendships.data.items.find((item) => item.counterpart.id === counterpart.id)
      : undefined;
  if (counterpartFriendship !== undefined) {
    friendship = {
      id: counterpartFriendship.friendship.id,
      status: counterpartFriendship.friendship.status,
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

  // The voice in use: the shadow voice, plus the friendship override when the owner set one.
  // A failed voice read leaves the indicator out rather than naming a voice the record does not
  // support (Screen 8 -> Voice indicator, FEAT-013).
  let voice: ThreadVoice | undefined;
  if (shadow.ok) {
    const shadowVoice = voiceFrom(shadow.data);
    const override =
      friendship === null
        ? null
        : await api.client.call("getFriendshipVoice", {
            path: { friendshipId: friendship.id },
          });
    voice = {
      tone: shadowVoice.tone,
      overrideTone: override !== null && override.ok ? voiceFrom(override.data).tone : null,
    };
  }

  const waiting = approvals.ok ? pendingApprovals(approvals.data.items, now) : [];
  const approval =
    waiting.find((item) => item.action.threadId === threadId) ?? null;
  // The hub belongs to the owner's shadow conversation: a confirmed proposal opens a friend
  // thread, and the approval that thread raises is surfaced back here (Screen 8 → Owner shadow).
  const isOwnerShadow = detail.thread.kind === "owner_shadow";
  const threadProposals = isOwnerShadow
    ? proposalViews(detail.proposals)
    : [];
  const spawnedApprovals =
    isOwnerShadow && approvals.ok
      ? spawnedApprovalViews(threadProposals, approvals.data.items)
      : [];

  const locale = user.ok ? user.data.locale : "en-US";
  const timeZone = user.ok ? user.data.timeZone : "UTC";
  const historyMessages = messages.ok ? history.messages : [];
  // Only the owner-shadow conversation teaches the shadow, so only it reads memories; the memory
  // content never leaves the owner-scoped read for any other thread (FEAT-002, Screen 8). The
  // memory list supplies the proposal's content; the reply's memoryOutcome decides whether that
  // card or either note is rendered (C-001 revision 15).
  const memories = isOwnerShadow
    ? await api.client.call("listShadowMemories", { query: { limit: 100 } })
    : null;
  const allMemories = memories !== null && memories.ok ? memories.data.items : [];
  const memoryRegion = memoryRegionFor({
    isOwnerShadow,
    messages: historyMessages,
    memories: allMemories,
    threadId,
  });
  const proposalItems: MemoryProposalItem[] = memoryRegion.proposals.map(
    (memory) => {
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
    },
  );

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
      memoryNotice={memoryRegion.notice}
      threadProposals={threadProposals}
      spawnedApprovals={spawnedApprovals}
      proposalsError={!approvals.ok}
      focusIntent={focus === "intent"}
      messagesError={!messages.ok}
      approvalsError={!approvals.ok}
      friendshipError={!friendships.ok && counterpart !== undefined}
      profileError={!friendships.ok || !blocks.ok}
      {...(voice === undefined ? {} : { voice })}
    />
  );
}

import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { Alert, ButtonLink } from "../../../../components/primitives";
import { getSessionApi } from "../../../../lib/api/server";

import { RetryButton } from "../../home/notices";
import { pendingApprovals } from "../../home/format";
import { ThreadScreen } from "./thread-screen";
import { threadCopy } from "./thread-copy";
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
  const [user, thread, messages, approvals, friendships] = await Promise.all([
    api.client.call("getCurrentUser"),
    api.client.call("getThread", { path: { threadId } }),
    api.client.call("listMessages", { path: { threadId }, query: { limit: 100 } }),
    api.client.call("listApprovals", { query: { status: "pending", limit: 100 } }),
    api.client.call("listFriendships", { query: { status: "accepted", limit: 100 } }),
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
  if (friendships.ok && counterpart !== undefined) {
    const match = friendships.data.items.find(
      (item) => item.counterpart.id === counterpart.id && item.friendship.status === "accepted",
    );
    if (match !== undefined) {
      friendship = {
        id: match.friendship.id,
        shadowConsent: match.friendship.shadowConsent,
      };
    }
  }

  const waiting = approvals.ok ? pendingApprovals(approvals.data.items, now) : [];
  const approval =
    waiting.find((item) => item.action.threadId === threadId) ?? null;

  return (
    <ThreadScreen
      thread={detail}
      messages={history.messages}
      heldMessages={history.heldMessages}
      approval={approval}
      friendship={friendship}
      currentUserId={currentUserId}
      locale={user.ok ? user.data.locale : "en-US"}
      timeZone={user.ok ? user.data.timeZone : "UTC"}
      initialNow={now.toISOString()}
      messagesError={!messages.ok}
      approvalsError={!approvals.ok}
      friendshipError={!friendships.ok && counterpart !== undefined}
    />
  );
}

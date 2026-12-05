import Link from "next/link";
import { redirect } from "next/navigation";

import type { ApiFailureCode } from "../../../../lib/api";
import { getSessionApi } from "../../../../lib/api/server";

import { threadCopy } from "./thread-copy";
import { readThreadHistory } from "./thread-projection";
import { ThreadScreen } from "./thread-screen";
import type { ApprovalListItem } from "./thread-types";

/**
 * C-001 revision 3 projects `UserView.timeZone`, but the committed generated client predates that
 * revision. Read the field defensively instead of casting the contract away; UTC is the default the
 * contract states for a new account.
 */
function readTimeZone(user: unknown): string {
  if (typeof user !== "object" || user === null || !("timeZone" in user)) return "UTC";
  return typeof user.timeZone === "string" && user.timeZone.length > 0 ? user.timeZone : "UTC";
}

/**
 * Screen 8: Thread (docs/Umbra/screens/08-thread.md; C-001).
 *
 * The page resolves the session on the server, reads the thread, its newest 50 messages, any pending
 * approval for the thread, and the friendship that carries shadow consent, then hands only projected
 * data to the client leaf. The bearer token never leaves the server (NFR-019).
 */
export default async function ThreadPage({
  params,
}: {
  params: Promise<{ threadId: string }>;
}) {
  const { threadId } = await params;
  const api = await getSessionApi();
  if (api === null) redirect("/welcome");

  const [threadResult, messagesResult, approvalsResult, friendshipsResult, userResult] =
    await Promise.all([
      api.client.call("getThread", { path: { threadId } }),
      api.client.call("listMessages", { path: { threadId }, query: { limit: 50 } }),
      api.client.call("listApprovals", { query: { status: "pending" } }),
      api.client.call("listFriendships", { query: { status: "accepted" } }),
      api.client.call("getCurrentUser"),
    ]);

  if (!threadResult.ok) {
    return (
      <ThreadUnavailable
        code={threadResult.failure.code}
        threadId={threadId}
        signedOut={threadResult.failure.code === "unauthenticated"}
      />
    );
  }
  if (!userResult.ok) {
    return (
      <ThreadUnavailable
        code={userResult.failure.code}
        threadId={threadId}
        signedOut={userResult.failure.code === "unauthenticated"}
      />
    );
  }
  if (!messagesResult.ok) {
    // The history is the screen; a partial thread without it is not a usable reading surface.
    return (
      <ThreadUnavailable
        code={messagesResult.failure.code}
        threadId={threadId}
        signedOut={messagesResult.failure.code === "unauthenticated"}
      />
    );
  }

  const thread = threadResult.data;
  const currentUser = userResult.data;
  const history = readThreadHistory(messagesResult.data.items);
  const counterpart = thread.users.find((user) => user.id !== currentUser.id);

  const friendshipItem = friendshipsResult.ok
    ? friendshipsResult.data.items.find(
        (item) =>
          counterpart !== undefined &&
          item.counterpart.id === counterpart.id &&
          item.friendship.status === "accepted",
      )
    : undefined;

  const pendingApproval: ApprovalListItem | undefined = approvalsResult.ok
    ? [...approvalsResult.data.items]
        .filter((item) => item.action.threadId === threadId)
        .sort(
          (first, second) =>
            Date.parse(first.approval.createdAt) - Date.parse(second.approval.createdAt),
        )[0]
    : undefined;

  return (
    <ThreadScreen
      thread={thread}
      messages={history.messages}
      approval={pendingApproval ?? null}
      friendship={
        friendshipItem === undefined
          ? null
          : {
              id: friendshipItem.friendship.id,
              shadowConsent: friendshipItem.friendship.shadowConsent,
            }
      }
      currentUserId={currentUser.id}
      locale={currentUser.locale}
      timeZone={readTimeZone(currentUser)}
      initialNow={new Date().toISOString()}
      // C-001 revision 8 projects the hold on message reads. The reader accepts both the
      // `ThreadMessage` envelope and a Message that carries its hold inline, so the screen renders
      // the real category, severity, reason, status, and the self-harm crisis state.
      heldMessages={history.heldMessages}
    />
  );
}

function ThreadUnavailable({
  code,
  threadId,
  signedOut = false,
}: {
  code: ApiFailureCode;
  threadId: string;
  signedOut?: boolean;
}) {
  const notFound = code === "not_found";
  const title = signedOut
    ? threadCopy.error.signedOutTitle
    : notFound
      ? threadCopy.error.notFoundTitle
      : threadCopy.error.title;
  const body = signedOut
    ? threadCopy.error.signedOutBody
    : notFound
      ? threadCopy.error.notFoundBody
      : threadCopy.error.body;
  const retryTarget = signedOut ? `/welcome?next=${encodeURIComponent(`/threads/${threadId}`)}` : `/threads/${threadId}`;

  return (
    <section className="mx-auto flex w-full max-w-3xl flex-col gap-4">
      <h1 className="font-display text-heading-1">{title}</h1>
      <p className="font-body text-body text-text-secondary">{body}</p>
      <div className="flex flex-wrap gap-2">
        <Link
          href={retryTarget}
          className="inline-flex min-h-12 items-center justify-center rounded-md bg-dusk-700 px-5 py-3 font-body text-label font-medium text-ink-100 hover:bg-dusk-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
        >
          {signedOut ? threadCopy.error.signIn : threadCopy.error.retry}
        </Link>
        <Link
          href="/threads"
          className="inline-flex min-h-12 items-center justify-center rounded-md border border-dusk-700 px-5 py-3 font-body text-label font-medium text-dusk-700 hover:bg-dusk-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 motion-reduce:transition-none"
        >
          {threadCopy.error.back}
        </Link>
      </div>
    </section>
  );
}

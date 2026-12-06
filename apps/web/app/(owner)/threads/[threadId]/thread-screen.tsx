import Link from "next/link";

import { Alert } from "../../../../components/primitives";

import { OfflineNotice, RetryButton } from "../../home/notices";
import { ThreadApproval } from "./thread-approval";
import { ThreadComposer } from "./thread-composer";
import { ThreadHeader } from "./thread-header";
import { ThreadLatest } from "./thread-latest";
import { ThreadMessages } from "./thread-messages";
import { ThreadOptions } from "./thread-options";
import { ThreadTelemetry } from "./thread-telemetry";
import { threadCopy } from "./thread-copy";
import { conversationHeader } from "./thread-format";
import type { ThreadScreenProps } from "./thread-types";

export interface ThreadScreenCompositionProps extends ThreadScreenProps {
  readonly messagesError: boolean;
  readonly approvalsError: boolean;
  readonly friendshipError: boolean;
}

/**
 * Screen 8, Thread. The latest agent message and the control that follows it own the screen; the
 * disclosure banner and the thread state sit above the exchange, and the composer stays secondary.
 */
export function ThreadScreen({
  thread,
  messages,
  approval,
  friendship,
  currentUserId,
  locale,
  timeZone,
  initialNow,
  heldMessages = [],
  messagesError,
  approvalsError,
  friendshipError,
}: ThreadScreenCompositionProps) {
  const header = conversationHeader(thread, currentUserId);
  const ownerName =
    thread.users.find((user) => user.id === currentUserId)?.displayName ??
    threadCopy.header.unknownOwner;
  const friendName = header.counterpart?.displayName ?? threadCopy.header.unknownFriend;
  const shadowName = thread.shadows[0]?.name ?? threadCopy.header.yourShadow;
  const isOwnerShadow = thread.thread.kind === "owner_shadow";
  const consentEnded = friendship?.shadowConsent === "none";
  const paused = thread.thread.status === "paused";
  const closed = thread.thread.status === "closed";
  const hasHold = heldMessages.length > 0;

  const disclosureTitle = isOwnerShadow
    ? threadCopy.disclosure.ownerShadowTitle
    : threadCopy.disclosure.title;
  const disclosureBody = isOwnerShadow
    ? threadCopy.disclosure.ownerShadowBody.replace("{shadow}", shadowName)
    : threadCopy.disclosure.body
        .replace("{owner}", ownerName)
        .replace("{friend}", friendName);

  const readOnlyReason = closed
    ? threadCopy.composer.readOnly
    : consentEnded
      ? threadCopy.composer.readOnly
      : paused
        ? threadCopy.composer.paused
        : null;

  return (
    <article className="mx-auto flex w-full max-w-3xl flex-col gap-6">
      <ThreadTelemetry kind={thread.thread.kind} />
      <ThreadLatest enabled={!messagesError && messages.length > 0} />

      <ThreadHeader
        title={header.title}
        status={thread.thread.status}
        options={
          <ThreadOptions
            threadId={thread.thread.id}
            status={thread.thread.status}
            friendshipId={friendship?.id ?? null}
            isOwnerShadow={isOwnerShadow}
          />
        }
      />

      <OfflineNotice title={threadCopy.offline.title} body={threadCopy.offline.body} />

      <Alert tone="info" title={disclosureTitle}>
        {disclosureBody}
      </Alert>

      {paused ? (
        <Alert tone="warning" title={threadCopy.paused.title}>
          <div className="flex flex-col gap-1">
            <p>{threadCopy.paused.body}</p>
            {hasHold ? <p>{threadCopy.paused.safety}</p> : null}
          </div>
        </Alert>
      ) : null}

      {consentEnded ? (
        <Alert tone="info" title={threadCopy.consentEnded.title}>
          {threadCopy.consentEnded.body}
        </Alert>
      ) : null}

      {messagesError ? (
        <Alert
          tone="error"
          title={threadCopy.error.title}
          action={<RetryButton label={threadCopy.error.retry} />}
        >
          {threadCopy.error.body}
        </Alert>
      ) : (
        <ThreadMessages
          messages={messages}
          heldMessages={heldMessages}
          users={thread.users}
          shadows={thread.shadows}
          currentUserId={currentUserId}
          locale={locale}
          timeZone={timeZone}
        />
      )}

      {approvalsError ? (
        <Alert
          tone="error"
          title={threadCopy.approval.errorTitle}
          action={<RetryButton label={threadCopy.error.retry} />}
        >
          {threadCopy.error.body}
        </Alert>
      ) : approval === null ? null : (
        <ThreadApproval
          threadId={thread.thread.id}
          item={approval}
          locale={locale}
          timeZone={timeZone}
          initialNow={initialNow}
        />
      )}

      {friendshipError ? (
        <p className="text-caption text-text-secondary">
          <Link href="/friends" className="text-dusk-500 underline-offset-2 hover:underline">
            {threadCopy.withdraw.manageInFriends}
          </Link>
        </p>
      ) : null}

      <ThreadComposer threadId={thread.thread.id} readOnlyReason={readOnlyReason} />
    </article>
  );
}

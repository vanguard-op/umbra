import Link from "next/link";

import { Alert, Icon } from "../../../../components/primitives";

import { OfflineNotice, RetryButton } from "../../home/notices";
import { ThreadApproval } from "./thread-approval";
import { ThreadBlockNotice } from "./thread-block-notice";
import { ThreadComposer } from "./thread-composer";
import { ThreadHeader } from "./thread-header";
import { ThreadLatest } from "./thread-latest";
import { ThreadMessages } from "./thread-messages";
import { ThreadOptions } from "./thread-options";
import { ThreadReportNotice } from "./thread-report-notice";
import { ThreadTelemetry } from "./thread-telemetry";
import { MemoryProposals } from "./thread-memory";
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
  report = null,
  reportsError = false,
  block = null,
  contactUnavailable = false,
  proposals = [],
  memoryNotice = null,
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
  // A block on either side is the stronger read-only state; the consent-ended notice would repeat it.
  const locked = contactUnavailable || block !== null;
  const consentEnded = friendship?.shadowConsent === "none" && !locked;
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

  // The two declared reply fallbacks sit with the reply they describe; the limited notice is the
  // stronger read, so an unavailable memory read never also claims the statement was not saved.
  const memoryNoticeRegion =
    memoryNotice === "limited" ? (
      <Alert tone="info" title={threadCopy.memory.limited} className="mt-4">
        {threadCopy.memory.limitedBody}
      </Alert>
    ) : memoryNotice === "not_saved" ? (
      <p role="status" className="mt-4 pl-4 text-caption text-text-secondary">
        {threadCopy.memory.notSaved}
      </p>
    ) : null;

  // A proposed memory belongs to the statement it came from, so its card sits inside the timeline
  // after the reply (Screen 8 → Memory proposal).
  const proposalRegion =
    proposals.length === 0 ? null : (
      <MemoryProposals threadId={thread.thread.id} items={proposals} />
    );

  // The decision belongs to the exchange it came from, so it renders inside the
  // timeline rather than as a detached block below it. An owner-shadow conversation never asks for
  // an action approval.
  const approvalRegion = isOwnerShadow ? null : locked ? null : approvalsError ? (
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
  );

  const timelineFooter = (
    <>
      {memoryNoticeRegion}
      {proposalRegion}
      {approvalRegion}
    </>
  );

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
            counterpartUserId={header.counterpart?.id ?? null}
            counterpartName={friendName}
            block={block}
            contactUnavailable={contactUnavailable}
          />
        }
      />

      <OfflineNotice title={threadCopy.offline.title} body={threadCopy.offline.body} />

      <section
        aria-label={disclosureTitle}
        className="flex items-start gap-2 rounded-sm bg-dusk-100 px-3 py-2"
      >
        <Icon name="info" size="sm" className="mt-0.5 text-dusk-700" />
        <div className="flex flex-col gap-0.5">
          <p className="text-label text-dusk-700">{disclosureTitle}</p>
          <p className="text-caption text-text-secondary">{disclosureBody}</p>
        </div>
      </section>

      <ThreadBlockNotice
        threadId={thread.thread.id}
        counterpartName={friendName}
        block={block}
        unavailable={contactUnavailable}
      />

      {paused && !locked ? (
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

      <ThreadReportNotice
        report={report}
        locale={locale}
        timeZone={timeZone}
        failed={reportsError}
      />

      {messagesError ? (
        <>
          <Alert
            tone="error"
            title={threadCopy.error.title}
            action={<RetryButton label={threadCopy.error.retry} />}
          >
            {threadCopy.error.body}
          </Alert>
          {timelineFooter}
        </>
      ) : (
        <ThreadMessages
          messages={messages}
          heldMessages={heldMessages}
          users={thread.users}
          shadows={thread.shadows}
          currentUserId={currentUserId}
          locale={locale}
          timeZone={timeZone}
          footer={timelineFooter}
        />
      )}

      {friendshipError ? (
        <p className="text-caption text-text-secondary">
          <Link href="/friends" className="text-dusk-500 underline-offset-2 hover:underline">
            {threadCopy.withdraw.manageInFriends}
          </Link>
        </p>
      ) : null}

      {locked ? null : (
        <ThreadComposer threadId={thread.thread.id} readOnlyReason={readOnlyReason} />
      )}
    </article>
  );
}

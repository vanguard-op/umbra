import Link from "next/link";

import { Alert, Icon } from "../../../../components/primitives";
import { pauseCausesFor } from "../../../../lib/threads/pause";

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
import { ThreadVoiceIndicator } from "./thread-voice";
import { MemoryProposals } from "./thread-memory";
import { ThreadProposals } from "./thread-proposals";
import type {
  ProposalView,
  SpawnedApprovalView,
} from "./thread-proposals-model";
import { fill, threadCopy } from "./thread-copy";
import {
  conversationHeader,
  displayNameForUser,
  formatDateTime,
  shadowProfileIdentity,
} from "./thread-format";
import type { ThreadScreenProps } from "./thread-types";

export interface ThreadScreenCompositionProps extends ThreadScreenProps {
  readonly messagesError: boolean;
  readonly approvalsError: boolean;
  readonly friendshipError: boolean;
  /** The friendship or block read failed, so the shadow profile cannot offer a contact action. */
  readonly profileError?: boolean;
  /** The owner's thread proposals and spawned threads (Screen 8 → Owner shadow, FEAT-004). */
  readonly threadProposals?: readonly ProposalView[];
  /** The approvals raised by spawned threads, surfaced in the owner's conversation. */
  readonly spawnedApprovals?: readonly SpawnedApprovalView[];
  /** The approvals read failed, so the spawned approval card retries in place. */
  readonly proposalsError?: boolean;
  /** The route named the intent composer, so it takes focus on mount. */
  readonly focusIntent?: boolean;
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
  profileError = false,
  voice,
  threadProposals = [],
  spawnedApprovals = [],
  proposalsError = false,
  focusIntent = false,
}: ThreadScreenCompositionProps) {
  const header = conversationHeader(thread, currentUserId);
  const profileIdentity = shadowProfileIdentity(thread, currentUserId);
  const ownerName =
    thread.users.find((user) => user.id === currentUserId)?.displayName ??
    threadCopy.header.unknownOwner;
  const friendName = header.counterpart?.displayName ?? threadCopy.header.unknownFriend;
  const shadowName = thread.shadows[0]?.name ?? threadCopy.header.yourShadow;
  const isOwnerShadow = thread.thread.kind === "owner_shadow";
  const ended = friendship?.status === "revoked";
  // A revoked friendship or a block on either side is the stronger read-only state; the
  // consent-ended notice would repeat it (Screen 8 → Ended, Blocked, Consent ended).
  const locked = ended || contactUnavailable || block !== null;
  const consentEnded = !ended && friendship?.shadowConsent === "none" && !locked;
  const pauseCauses = pauseCausesFor(thread.thread);
  const paused = pauseCauses.length > 0;
  const closed = thread.thread.status === "closed";
  const pauserName =
    displayNameForUser(thread.thread.pausedByUserId ?? undefined, thread.users) ??
    threadCopy.paused.ownerUnknown;
  const pausedAtLabel =
    thread.thread.pausedAt === undefined || thread.thread.pausedAt === null
      ? null
      : formatDateTime(thread.thread.pausedAt, locale, timeZone);

  const disclosureTitle = isOwnerShadow
    ? threadCopy.disclosure.ownerShadowTitle
    : threadCopy.disclosure.title;
  const disclosureBody = isOwnerShadow
    ? threadCopy.disclosure.ownerShadowBody.replace("{shadow}", shadowName)
    : threadCopy.disclosure.body
        .replace("{owner}", ownerName)
        .replace("{friend}", friendName);

  // An owner pause holds shadow replies only; both owners can still write (FEAT-004).
  const readOnlyReason =
    closed || consentEnded ? threadCopy.composer.readOnly : null;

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

  // The proposal and the spawned thread it opens belong to the owner's shadow conversation; a
  // friend thread renders neither (Screen 8 → Owner shadow).
  const threadProposalRegion =
    isOwnerShadow && threadProposals.length > 0
      ? (
          <ThreadProposals
            threadId={thread.thread.id}
            items={threadProposals}
            approvals={spawnedApprovals}
            approvalsError={proposalsError}
            shadowName={shadowName}
            locale={locale}
            timeZone={timeZone}
            initialNow={initialNow}
          />
        )
      : null;

  const firstProposed = threadProposals.find(
    (item) => !item.confirmed && !item.cancelled,
  );
  const proposedCardId =
    isOwnerShadow && firstProposed !== undefined
      ? `thread-proposal-${firstProposed.id}`
      : null;

  const timelineFooter = (
    <>
      {threadProposalRegion}
      {memoryNoticeRegion}
      {proposalRegion}
      {approvalRegion}
    </>
  );

  return (
    <article className="mx-auto flex w-full max-w-3xl flex-col gap-6">
      <ThreadTelemetry kind={thread.thread.kind} />
      <ThreadLatest
        enabled={(!messagesError && messages.length > 0) || threadProposals.length > 0}
        {...(proposedCardId === null ? {} : { anchorId: proposedCardId })}
      />

      <ThreadHeader
        threadId={thread.thread.id}
        title={header.title}
        // A revoked friendship reads as closed even before the thread record catches up.
        status={ended ? "closed" : thread.thread.status}
        profile={{
          identity: profileIdentity,
          counterpartName: friendName,
          counterpartUserId: header.counterpart?.id ?? null,
          friendshipId: friendship?.id ?? null,
          consent: friendship?.shadowConsent ?? null,
          block,
          contactUnavailable,
          ended,
          failed: profileError,
        }}
        options={
          <ThreadOptions
            threadId={thread.thread.id}
            status={thread.thread.status}
            pauseCauses={pauseCauses}
            pausedByUserId={thread.thread.pausedByUserId ?? null}
            currentUserId={currentUserId}
            consentEnded={consentEnded}
            friendshipId={friendship?.id ?? null}
            isOwnerShadow={isOwnerShadow}
            counterpartUserId={header.counterpart?.id ?? null}
            counterpartName={friendName}
            block={block}
            contactUnavailable={contactUnavailable}
            ended={ended}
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

      {voice === undefined ? null : (
        <ThreadVoiceIndicator voice={voice} friendName={friendName} />
      )}

      {ended ? null : (
        <ThreadBlockNotice
          threadId={thread.thread.id}
          counterpartName={friendName}
          block={block}
          unavailable={contactUnavailable}
        />
      )}

      {ended ? (
        <Alert tone="info" title={threadCopy.friendshipEnded.title}>
          {threadCopy.friendshipEnded.body}
        </Alert>
      ) : null}

      {paused && !locked
        ? pauseCauses.map((cause) =>
            cause === "owner" ? (
              <Alert
                key={cause}
                tone="warning"
                title={fill(threadCopy.paused.ownerTitle, { name: pauserName })}
              >
                {pausedAtLabel === null
                  ? fill(threadCopy.paused.ownerBodyNoTime, { name: pauserName })
                  : fill(threadCopy.paused.ownerBody, {
                      name: pauserName,
                      when: pausedAtLabel,
                    })}
              </Alert>
            ) : cause === "safety" ? (
              <Alert key={cause} tone="warning" title={threadCopy.paused.safetyTitle}>
                {threadCopy.paused.safety}
              </Alert>
            ) : (
              <Alert key={cause} tone="warning" title={threadCopy.paused.providerTitle}>
                {threadCopy.paused.provider}
              </Alert>
            ),
          )
        : null}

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
          isOwnerShadow={isOwnerShadow}
          shadowName={shadowName}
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
        <ThreadComposer
          threadId={thread.thread.id}
          readOnlyReason={readOnlyReason}
          mode={isOwnerShadow ? "intent" : "message"}
          shadowName={shadowName}
          focusOnMount={isOwnerShadow && focusIntent}
        />
      )}
    </article>
  );
}

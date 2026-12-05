/**
 * Message list for Screen 8 (FEAT-004, FEAT-009, FEAT-011).
 *
 * Shadow messages carry the agent badge and the owner's name, the latest agent message is the
 * screen's visual focus, and a held or blocked message is visible only to its sender with the
 * reason and a support path. New shadow messages are announced politely.
 */
import type { Ref } from "react";

import { Alert, Badge, EmptyState } from "../../../../components/primitives";

import { threadCopy, fill } from "./thread-copy";
import {
  chronological,
  displayNameForUser,
  formatMessageTime,
  formatSeverity,
  holdCategoryLabel,
  holdStatusLabel,
  ownerNameForShadow,
} from "./thread-format";
import type { HeldMessage, HoldStatus, Message, Shadow, ThreadDetail } from "./thread-types";
import { deliveryStatus, isOwnMessage } from "./thread-types";

/** The one support channel operations.md declares for standard and safety tiers. */
const SUPPORT_HREF = "mailto:support@umbra.app";

export interface MessageListProps {
  thread: ThreadDetail;
  messages: readonly Message[];
  currentUserId: string;
  locale: string;
  timeZone: string;
  heldMessages: readonly HeldMessage[];
  /** Optimistic messages that the server has not confirmed yet. */
  pendingIds: ReadonlySet<string>;
  latestShadowMessageId: string | undefined;
  /** The one message the screen scrolls into view: the latest agent message. */
  latestMessageRef?: Ref<HTMLLIElement>;
}

function heldFor(
  message: Message,
  heldMessages: readonly HeldMessage[],
): HeldMessage | undefined {
  return heldMessages.find((hold) => hold.messageId === message.id);
}

function senderLabel(
  message: Message,
  thread: ThreadDetail,
  currentUserId: string,
): { name: string; owner: string | undefined; shadow: Shadow | undefined } {
  if (message.senderType === "system") {
    return { name: threadCopy.messages.system, owner: undefined, shadow: undefined };
  }
  if (message.senderType === "human") {
    const name =
      message.senderUserId === currentUserId
        ? threadCopy.messages.you
        : (displayNameForUser(message.senderUserId, thread.users) ?? threadCopy.messages.you);
    return { name, owner: undefined, shadow: undefined };
  }
  const shadow = thread.shadows.find((candidate) => candidate.id === message.senderShadowId);
  return {
    name: message.disclosureLabel.length > 0 ? message.disclosureLabel : threadCopy.header.agent,
    owner: ownerNameForShadow(shadow, thread.users),
    shadow,
  };
}

function HeldNotice({
  message,
  hold,
  locale,
}: {
  message: Message;
  hold: HeldMessage | undefined;
  locale: string;
}) {
  const messageStatus = deliveryStatus(message);
  // The projected hold's review state wins; the message status is only the fallback while a hold
  // is still being read back from an older gateway (C-001 revision 8).
  const status: HoldStatus =
    hold?.status ?? (messageStatus === "blocked" ? "blocked" : "held");
  const blocked = status === "blocked";
  const title = blocked ? threadCopy.messages.blockedTitle : threadCopy.messages.heldTitle;
  const body = blocked ? threadCopy.messages.blockedBody : threadCopy.messages.heldBody;

  return (
    <Alert
      tone={blocked ? "danger" : "warning"}
      title={title}
      action={
        <a
          href={SUPPORT_HREF}
          className="inline-flex min-h-12 items-center rounded-md px-3 py-2 font-body text-label font-medium text-dusk-700 underline decoration-1 underline-offset-2 hover:text-dusk-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500 tablet:min-h-0"
        >
          {threadCopy.messages.support}
        </a>
      }
    >
      <p>{body}</p>
      <dl className="mt-2 grid gap-1">
        <div className="flex flex-wrap gap-2">
          <dt className="font-body text-caption font-medium text-text-secondary">
            {threadCopy.messages.categoryLabel}
          </dt>
          <dd className="font-body text-caption text-text-primary">
            {holdCategoryLabel(hold?.category ?? null)}
          </dd>
        </div>
        {hold === undefined ? null : (
          <div className="flex flex-wrap gap-2">
            <dt className="font-body text-caption font-medium text-text-secondary">
              {threadCopy.messages.severityLabel}
            </dt>
            <dd className="font-body text-caption text-text-primary">
              {formatSeverity(hold.severity, locale)}
            </dd>
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          <dt className="font-body text-caption font-medium text-text-secondary">
            {threadCopy.messages.statusLabel}
          </dt>
          <dd className="font-body text-caption text-text-primary">
            {holdStatusLabel(status)}
          </dd>
        </div>
        <div className="flex flex-wrap gap-2">
          <dt className="font-body text-caption font-medium text-text-secondary">
            {threadCopy.messages.reasonLabel}
          </dt>
          <dd className="font-body text-caption text-text-primary">
            {hold?.reason ??
              (blocked ? threadCopy.messages.genericBlockedReason : threadCopy.messages.genericHeldReason)}
          </dd>
        </div>
      </dl>
    </Alert>
  );
}

function MessageRow({
  message,
  thread,
  currentUserId,
  locale,
  timeZone,
  hold,
  pending,
  focused,
  rowRef,
}: {
  message: Message;
  thread: ThreadDetail;
  currentUserId: string;
  locale: string;
  timeZone: string;
  hold: HeldMessage | undefined;
  pending: boolean;
  focused: boolean;
  rowRef?: Ref<HTMLLIElement>;
}) {
  const status = deliveryStatus(message);
  const own = isOwnMessage(message, currentUserId, thread.shadows);
  const heldOrBlocked = status === "held" || status === "blocked";

  // A held message is visible only to its sender (FEAT-011). The other participant sees the thread
  // pause and, for self-harm risk, the crisis resources owned by the screen.
  if (heldOrBlocked && !own) return null;

  if (message.senderType === "system") {
    return (
      <li className="flex flex-col items-center gap-1">
        <p className="max-w-prose rounded-md bg-ink-200 px-3 py-2 text-center font-body text-caption text-text-secondary">
          {message.body}
        </p>
        <time
          dateTime={message.createdAt}
          className="font-mono text-caption text-text-secondary"
        >
          {formatMessageTime(message.createdAt, locale, timeZone)}
        </time>
      </li>
    );
  }

  const sender = senderLabel(message, thread, currentUserId);
  const isAgent = message.senderType === "shadow";

  return (
    <li
      ref={rowRef}
      className={`flex flex-col gap-2 ${own ? "items-end" : "items-start"}`}
    >
      <article
        className={[
          "max-w-prose rounded-lg border px-4 py-3 shadow-1",
          own
            ? "border-dusk-300 bg-dusk-100 text-dusk-900"
            : "border-border bg-surface-secondary text-text-primary",
          isAgent && focused ? "border-dusk-500 shadow-2" : "",
        ]
          .filter(Boolean)
          .join(" ")}
      >
        <div className="flex flex-wrap items-center gap-2">
          {isAgent ? (
            <Badge tone="accent" icon={<span aria-hidden="true">●</span>}>
              {threadCopy.header.agent}
            </Badge>
          ) : null}
          <span className="font-body text-label font-medium">{sender.name}</span>
          {isAgent && sender.owner !== undefined ? (
            <span className="font-body text-caption text-text-secondary">
              {fill(threadCopy.messages.forOwner, { owner: sender.owner })}
            </span>
          ) : null}
          <time
            dateTime={message.createdAt}
            className="font-mono text-caption text-text-secondary"
          >
            {formatMessageTime(message.createdAt, locale, timeZone)}
          </time>
          {pending ? (
            <span className="font-body text-caption text-text-secondary">
              {threadCopy.messages.sending}
            </span>
          ) : null}
          {heldOrBlocked ? (
            <Badge tone={status === "blocked" ? "danger" : "warning"}>
              {status === "blocked" ? threadCopy.messages.blocked : threadCopy.messages.held}
            </Badge>
          ) : null}
          {status === "failed" ? (
            <Badge tone="danger">{threadCopy.messages.failed}</Badge>
          ) : null}
        </div>

        <p className="mt-2 whitespace-pre-wrap break-words font-body text-body-lg">
          {message.body}
        </p>
      </article>

      {heldOrBlocked ? (
        <div className="w-full max-w-prose">
          <HeldNotice message={message} hold={hold} locale={locale} />
        </div>
      ) : null}
    </li>
  );
}

/**
 * Renders the history oldest first. The screen scrolls the newest message and the control after it
 * into view on mount, so the declared visual focus owns the first view.
 */
export function MessageList({
  thread,
  messages,
  currentUserId,
  locale,
  timeZone,
  heldMessages,
  pendingIds,
  latestShadowMessageId,
  latestMessageRef,
}: MessageListProps) {
  const ordered = chronological(messages);
  if (ordered.length === 0) {
    return (
      <EmptyState title={threadCopy.messages.emptyTitle}>
        {threadCopy.messages.emptyBody}
      </EmptyState>
    );
  }

  return (
    <div aria-live="polite" aria-relevant="additions">
      <ol aria-label={threadCopy.messages.regionLabel} className="flex flex-col gap-4">
        {ordered.map((message) => (
          <MessageRow
            key={message.id}
            message={message}
            thread={thread}
            currentUserId={currentUserId}
            locale={locale}
            timeZone={timeZone}
            hold={heldFor(message, heldMessages)}
            pending={pendingIds.has(message.id)}
            focused={message.id === latestShadowMessageId}
            rowRef={message.id === latestShadowMessageId ? latestMessageRef : undefined}
          />
        ))}
      </ol>
    </div>
  );
}

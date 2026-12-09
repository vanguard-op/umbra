
import type { ReactNode } from "react";

import { Alert, Badge, Icon, type BadgeTone } from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";
import {
  chronological,
  dayKey,
  formatDay,
  formatMessageTime,
  holdCategoryLabel,
  holdStatusLabel,
} from "./thread-format";
import { CrisisResources } from "./thread-crisis";
import type {
  DeliveryStatus,
  HeldMessage,
  Message,
  Shadow,
  UserSummary,
} from "./thread-types";
import { isOwnMessage } from "./thread-types";

const GROUP_WINDOW_MS = 10 * 60 * 1_000;

export interface ThreadMessagesProps {
  readonly messages: readonly Message[];
  readonly heldMessages: readonly HeldMessage[];
  readonly users: readonly UserSummary[];
  readonly shadows: readonly Shadow[];
  readonly currentUserId: string;
  readonly locale: string;
  readonly timeZone: string;
  /** The decision card that follows the exchange, inside the same timeline. */
  readonly footer?: ReactNode;
  /** The owner-shadow conversation prompts for an intent instead of a first message. */
  readonly isOwnerShadow?: boolean;
  /** The shadow's name, used by the owner-shadow empty prompt. */
  readonly shadowName?: string;
}

function senderKey(message: Message): string {
  if (message.senderType === "shadow") return `shadow:${message.senderShadowId ?? "unknown"}`;
  if (message.senderType === "human") return `human:${message.senderUserId ?? "unknown"}`;
  return "system";
}

function senderLabel(
  message: Message,
  users: readonly UserSummary[],
  currentUserId: string,
): string {
  if (message.senderType === "system") return threadCopy.messages.system;
  if (message.senderType === "shadow") return message.disclosureLabel;
  if (message.senderUserId === currentUserId) return threadCopy.messages.you;
  return (
    users.find((user) => user.id === message.senderUserId)?.displayName ??
    threadCopy.header.unknownFriend
  );
}

function deliveryBadge(
  status: DeliveryStatus,
): { label: string; tone: BadgeTone } | null {
  switch (status) {
    case "held":
      return { label: threadCopy.messages.held, tone: "warning" };
    case "blocked":
      return { label: threadCopy.messages.blocked, tone: "danger" };
    case "failed":
      return { label: threadCopy.messages.failed, tone: "danger" };
    default:
      return null;
  }
}

function holdFor(
  message: Message,
  heldMessages: readonly HeldMessage[],
): HeldMessage | null {
  return heldMessages.find((hold) => hold.messageId === message.id) ?? null;
}

function HeldNotice({ hold }: { hold: HeldMessage | null }) {
  if (hold === null) return null;
  const blocked = hold.status === "blocked";
  return (
    <Alert
      tone={blocked ? "error" : "warning"}
      title={blocked ? threadCopy.messages.blockedTitle : threadCopy.messages.heldTitle}
      className="mt-3"
    >
      <div className="flex flex-col gap-3">
        <p>
          <span className="text-caption text-text-secondary">
            {threadCopy.messages.reasonLabel}:{" "}
          </span>
          {hold.reason}
        </p>
        <dl className="grid grid-cols-1 gap-1 text-caption phablet:grid-cols-2">
          <div>
            <dt className="text-text-secondary">{threadCopy.messages.categoryLabel}</dt>
            <dd>{holdCategoryLabel(hold.category)}</dd>
          </div>
          <div>
            <dt className="text-text-secondary">{threadCopy.messages.statusLabel}</dt>
            <dd>{holdStatusLabel(hold.status)}</dd>
          </div>
        </dl>
        <div className="flex flex-col gap-1">
          <a
            href="mailto:support@umbra.app"
            className="text-label text-dusk-500 underline-offset-2 hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            {threadCopy.messages.support}
          </a>
          <p className="text-caption text-text-secondary">{threadCopy.messages.supportNote}</p>
        </div>
      </div>
    </Alert>
  );
}

/**
 * Screen 8's message list. Consecutive messages from one sender group under one label; the agent
 * badge repeats on every shadow group, so the disclosure survives a screen reader and greyscale
 * (FEAT-009). A hold renders in place with its category, reason, status, and support action.
 */
export function ThreadMessages({
  messages,
  heldMessages,
  users,
  shadows,
  currentUserId,
  locale,
  timeZone,
  footer,
  isOwnerShadow = false,
  shadowName = threadCopy.header.yourShadow,
}: ThreadMessagesProps) {
  const ordered = chronological(messages);
  const lastMessage = ordered[ordered.length - 1];
  const hasSelfHarmHold = heldMessages.some(
    (hold) => hold.category === "self_harm" && hold.status !== "cleared",
  );

  if (ordered.length === 0) {
    return (
      <section
        aria-labelledby="thread-empty-heading"
        className="flex flex-col items-center gap-2 py-8 text-center"
      >
        <Icon name="conversations" size="lg" className="text-text-secondary" />
        <h2 id="thread-empty-heading" className="text-heading-2 text-text-primary">
          {isOwnerShadow
            ? threadCopy.messages.ownerShadowEmptyTitle
            : threadCopy.messages.emptyTitle}
        </h2>
        <p className="max-w-prose text-body text-text-secondary">
          {isOwnerShadow
            ? threadCopy.messages.ownerShadowEmptyBody.replace("{shadow}", shadowName)
            : threadCopy.messages.emptyBody}
        </p>
        {footer === undefined ? null : (
          <div className="w-full text-left">{footer}</div>
        )}
      </section>
    );
  }

  let previousSender = "";
  let previousTime = 0;
  let previousDay = "";

  return (
    <section aria-labelledby="thread-messages-heading" className="flex flex-col">
      <h2 id="thread-messages-heading" className="sr-only">
        {threadCopy.messages.regionLabel}
      </h2>
      <div
        role="log"
        aria-label={threadCopy.messages.regionLabel}
        aria-live="polite"
        aria-relevant="additions"
        className="flex flex-col"
      >
        {ordered.map((message) => {
          const own = isOwnMessage(message, currentUserId, shadows);
          const key = senderKey(message);
          const time = Date.parse(message.createdAt);
          const day = dayKey(message.createdAt, timeZone);
          const startsDay = day !== previousDay;
          const newGroup =
            startsDay ||
            key !== previousSender ||
            !Number.isFinite(time) ||
            time - previousTime > GROUP_WINDOW_MS;
          previousSender = key;
          previousTime = time;
          previousDay = day;

          const badge = deliveryBadge(message.status);
          const hold = holdFor(message, heldMessages);
          const notice = hold !== null && hold.status !== "cleared" ? hold : null;
          const label = senderLabel(message, users, currentUserId);
          const latest = message.id === lastMessage?.id;

          return (
            <div key={message.id} className="flex flex-col">
              {startsDay ? (
                <p className="border-b border-border py-3 font-mono text-caption text-text-secondary">
                  {formatDay(message.createdAt, locale, timeZone)}
                </p>
              ) : null}

              <article
                id={latest ? "thread-latest" : undefined}
                aria-label={
                  message.senderType === "shadow"
                    ? `${label}. ${threadCopy.header.agent}.`
                    : label
                }
                className={
                  own
                    ? "flex flex-col gap-1 border-l-2 border-dusk-300 py-3 pl-4"
                    : "flex flex-col gap-1 border-l-2 border-transparent py-3 pl-4"
                }
              >
                {newGroup ? (
                  <div className="flex flex-wrap items-baseline gap-2">
                    <span className="text-label text-text-primary">{label}</span>
                    {message.senderType === "shadow" ? (
                      <Badge tone="accent">{threadCopy.header.agent}</Badge>
                    ) : null}
                    <time
                      dateTime={message.createdAt}
                      className="font-mono text-caption text-text-secondary"
                    >
                      {formatMessageTime(message.createdAt, locale, timeZone)}
                    </time>
                    {badge === null ? null : (
                      <Badge tone={badge.tone}>{badge.label}</Badge>
                    )}
                  </div>
                ) : null}
                <p className="max-w-prose text-body-lg whitespace-pre-wrap text-text-primary">
                  {message.body}
                </p>
              </article>

              <HeldNotice hold={notice} />
            </div>
          );
        })}
      </div>

      {hasSelfHarmHold ? <CrisisResources /> : null}
      {footer === undefined ? null : footer}
    </section>
  );
}

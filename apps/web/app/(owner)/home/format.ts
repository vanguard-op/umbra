/**
 * Time and selection helpers for Screens 6 and 7 (FEAT-004, FEAT-007).
 *
 * A thread row and an approval card show a relative time rather than a wall clock: the owner web
 * session has no time-zone field yet, and `Intl.RelativeTimeFormat` reads the same in every zone.
 */
import type { components } from "../../../lib/api/schema";
import { pauseCausesFor, type PauseCause } from "../../../lib/threads/pause";

import { memoryKindLabel } from "../settings/format";

import { conversationsCopy, homeCopy } from "./copy";
import type { ShadowCardView } from "./shadow-card";
import type { ShadowRowState, ShadowRowView } from "./shadow-row";
import type { ThreadRowData, ThreadRowDecision } from "./thread-row";

/**
 * The generated client predates C-001 revision 14, so the list item's thread carries the three
 * pause properties locally (see thread-types.ts). They are the only shape change the row reads.
 */
type ThreadListItem = Omit<components["schemas"]["ThreadListItem"], "thread"> & {
  thread: components["schemas"]["Thread"] & {
    pauseCauses?: readonly PauseCause[];
    pausedByUserId?: string | null;
    pausedAt?: string | null;
  };
};
type ShadowMemory = components["schemas"]["ShadowMemory"];
type PendingDecision = components["schemas"]["PendingDecision"];
const SECOND = 1_000;
const MINUTE = 60 * SECOND;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const RECENT_THREAD_DAYS = 7;

function safeLocale(locale: string | undefined): string {
  if (locale === undefined || locale.length === 0) return "en-US";
  try {
    Intl.DateTimeFormat(locale);
    return locale;
  } catch {
    return "en-US";
  }
}

/**
 * Formats an instant relative to `now`; anything beyond a week uses a short calendar date.
 * An unparseable value returns the row's fallback label instead of "Invalid Date".
 */
export function formatRelative(
  value: string,
  now: Date,
  locale: string | undefined,
  fallback = "",
): string {
  const time = Date.parse(value);
  if (!Number.isFinite(time)) return fallback;

  const resolved = safeLocale(locale);
  const difference = time - now.getTime();
  const magnitude = Math.abs(difference);
  const relative = new Intl.RelativeTimeFormat(resolved, { numeric: "auto" });

  if (magnitude < MINUTE) {
    return relative.format(Math.round(difference / SECOND), "second");
  }
  if (magnitude < HOUR) {
    return relative.format(Math.round(difference / MINUTE), "minute");
  }
  if (magnitude < DAY) {
    return relative.format(Math.round(difference / HOUR), "hour");
  }
  if (magnitude < RECENT_THREAD_DAYS * DAY) {
    return relative.format(Math.round(difference / DAY), "day");
  }

  return new Intl.DateTimeFormat(resolved, {
    month: "short",
    day: "numeric",
    ...(new Date(time).getUTCFullYear() === now.getUTCFullYear()
      ? {}
      : { year: "numeric" }),
  }).format(new Date(time));
}

/** A thread is active on Home when it was touched inside the seven-day window. */
export function isRecentThread(
  item: { thread: { lastMessageAt: string } },
  now: Date,
): boolean {
  const time = Date.parse(item.thread.lastMessageAt);
  if (!Number.isFinite(time)) return false;
  return time >= now.getTime() - RECENT_THREAD_DAYS * DAY;
}

/** Home lists the most recently touched thread first. */
export function recentThreads<
  T extends { thread: { lastMessageAt: string } },
>(items: readonly T[], now: Date): T[] {
  return items
    .filter((item) => isRecentThread(item, now))
    .sort(
      (first, second) =>
        Date.parse(second.thread.lastMessageAt) - Date.parse(first.thread.lastMessageAt),
    );
}

/**
 * Home's Active threads list holds threads with other people; the owner-shadow conversation is the
 * Your shadow card's own entry and never repeats there (Screen 6 → Active threads).
 */
export function activeThreads<T extends { thread: { kind: string; lastMessageAt: string } }>(
  items: readonly T[],
  now: Date,
): T[] {
  return recentThreads(
    items.filter((item) => item.thread.kind !== "owner_shadow"),
    now,
  );
}

/**
 * The open conversation with the owner's own shadow, most recently touched first (Screen 6). A
 * closed conversation no longer accepts messages, so the card offers a fresh start instead.
 */
export function ownerShadowThread<
  T extends { thread: { kind: string; status: string; lastMessageAt: string } },
>(items: readonly T[]): T | undefined {
  return [...items]
    .filter(
      (item) =>
        item.thread.kind === "owner_shadow" && item.thread.status !== "closed",
    )
    .sort(
      (first, second) =>
        Date.parse(second.thread.lastMessageAt) -
        Date.parse(first.thread.lastMessageAt),
    )[0];
}

/** Proposed memories that still wait on the owner, newest first (Screen 6 → Your shadow card). */
export function proposedMemories(items: readonly ShadowMemory[]): ShadowMemory[] {
  return items
    .filter((memory) => memory.status === "proposed")
    .sort(
      (first, second) =>
        Date.parse(second.createdAt) - Date.parse(first.createdAt),
    );
}

/**
 * The card's three declared states in one projection (Screen 6 → Your shadow card). A proposal is
 * only actionable through the owner-shadow conversation, so a proposal without one leaves the card
 * on Start until the conversation exists.
 */
export function shadowCardFor(input: {
  readonly shadowName: string;
  readonly thread: { readonly thread: { readonly id: string } } | undefined;
  readonly proposals: readonly ShadowMemory[];
}): ShadowCardView {
  const threadId = input.thread?.thread.id;
  // The card is one of the two entries into the hub, so it lands on the intent composer
  // (Flow 12 step 2). The proposal state anchors the proposal itself instead.
  const threadHref =
    threadId === undefined ? null : `/threads/${threadId}?focus=intent`;
  const conversationHref = threadId === undefined ? null : `/threads/${threadId}`;
  // The card opens the conversation at the proposal, so only a proposal sourced from that
  // conversation can be the one it names.
  const proposal =
    threadId === undefined
      ? undefined
      : input.proposals.find((memory) => memory.sourceThreadId === threadId);

  return {
    shadowName: input.shadowName,
    threadHref,
    proposal:
      proposal === undefined || conversationHref === null
        ? null
        : {
            id: proposal.id,
            kindLabel: memoryKindLabel(proposal.kind),
            statement: proposal.content,
            href: `${conversationHref}#memory-proposal-${proposal.id}`,
          },
  };
}

/**
 * Conversations puts the row with the clearest next action first: a thread waiting on the owner,
 * then the most recently touched.
 */
export function conversationThreads<
  T extends { thread: { lastMessageAt: string }; waitingForOwner: boolean },
>(items: readonly T[]): T[] {
  return [...items].sort((first, second) => {
    if (first.waitingForOwner !== second.waitingForOwner) {
      return first.waitingForOwner ? -1 : 1;
    }
    return (
      Date.parse(second.thread.lastMessageAt) - Date.parse(first.thread.lastMessageAt)
    );
  });
}

/**
 * The pinned shadow row's state (Screen 7 → Shadow row). A waiting proposal outranks a waiting
 * reply or approval because it is the decision that starts the next conversation; quiet is the
 * absence of all three. The row always opens the intent composer when the conversation exists.
 */
export function shadowRowFor(input: {
  readonly shadowName: string;
  readonly shadowError: boolean;
  readonly thread: { readonly thread: { readonly id: string; readonly lastMessageAt: string } } | undefined;
  readonly shadowReplyWaiting: boolean;
  readonly proposedFriend: string | null;
  readonly approvalFriend: string | null;
  readonly now: Date;
  readonly locale: string;
}): ShadowRowView {
  const state: ShadowRowState =
    input.proposedFriend !== null
      ? "proposal"
      : input.approvalFriend !== null || input.shadowReplyWaiting
        ? "waiting"
        : "quiet";

  const stateLabel =
    state === "proposal"
      ? conversationsCopy.shadowRow.proposal
      : state === "waiting"
        ? conversationsCopy.shadowRow.waiting
        : conversationsCopy.shadowRow.quiet;

  const detail =
    state === "proposal"
      ? conversationsCopy.shadowRow.proposalDetail(input.proposedFriend ?? input.shadowName)
      : state === "waiting"
        ? input.approvalFriend !== null
          ? conversationsCopy.shadowRow.waitingApproval(input.approvalFriend)
          : conversationsCopy.shadowRow.waitingReply(input.shadowName)
        : conversationsCopy.shadowRow.quietDetail;

  const threadId = input.thread?.thread.id;
  return {
    shadowName: input.shadowName,
    href: threadId === undefined ? null : `/threads/${threadId}?focus=intent`,
    state,
    stateLabel,
    detail,
    timeLabel:
      input.thread === undefined
        ? ""
        : formatRelative(
            input.thread.thread.lastMessageAt,
            input.now,
            input.locale,
            conversationsCopy.rows.unknownTime,
          ),
    ...(input.thread === undefined ? {} : { timeIso: input.thread.thread.lastMessageAt }),
    error: input.shadowError,
  };
}

/** Pending approvals that can still be decided, soonest expiry first. */
export function pendingApprovals<
  T extends { approval: { status: string; expiresAt: string } },
>(items: readonly T[], now: Date): T[] {
  return items
    .filter(
      (item) =>
        item.approval.status === "pending" &&
        Date.parse(item.approval.expiresAt) > now.getTime(),
    )
    .sort(
      (first, second) =>
        Date.parse(first.approval.expiresAt) - Date.parse(second.approval.expiresAt),
    );
}

const CURRENCY_BY_LOCALE: Readonly<Record<string, string>> = {
  "en-US": "USD",
  "en-GB": "GBP",
};

/**
 * A cost in the action's own currency when the contract names one, otherwise the launch locale's
 * currency; zero reads as "No cost" beside the approval.
 */
export function formatCost(
  costCents: number,
  locale: string | undefined,
  currency?: string,
): string {
  if (!Number.isFinite(costCents) || costCents <= 0) return homeCopy.noCost;
  const resolved = safeLocale(locale);
  const code = currency ?? CURRENCY_BY_LOCALE[resolved] ?? "USD";
  try {
    return new Intl.NumberFormat(resolved, { style: "currency", currency: code }).format(
      costCents / 100,
    );
  } catch {
    return `${code} ${(costCents / 100).toFixed(2)}`;
  }
}

/**
 * The digest hour is a local wall-clock hour in the owner's zone, so it is rendered on a neutral
 * date with UTC as the zone: the label names the owner's own hour rather than the server's.
 */
export function formatDigestHour(hour: number, locale: string | undefined): string {
  const resolved = safeLocale(locale);
  const bounded = Math.min(23, Math.max(0, Math.trunc(hour)));
  try {
    return new Intl.DateTimeFormat(resolved, {
      hour: "numeric",
      minute: "2-digit",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(2020, 0, 1, bounded, 0)));
  } catch {
    return `${bounded}:00`;
  }
}

export function approvalRiskLabel(riskLevel: "low" | "medium" | "high"): string {
  return homeCopy.risk[riskLevel];
}

export function approvalCategoryLabel(
  category: "messaging" | "scheduling" | "purchase" | "data_share",
): string {
  return homeCopy.categories[category];
}

/**
 * A paused row names every cause holding it (Screen 7 → Thread row, Paused). An owner pause names
 * the pausing owner, so the viewer reads "Paused by you" for their own pause and the friend's name
 * for the other owner's; a safety or provider cause reads as itself.
 */
function pausedLabel(
  thread: ThreadListItem["thread"],
  counterpartName: string,
  viewerId: string | undefined,
): string {
  const labels = pauseCausesFor(thread).map((cause) => {
    if (cause === "owner") {
      const pausedByViewer =
        viewerId !== undefined && thread.pausedByUserId === viewerId;
      return pausedByViewer
        ? conversationsCopy.rows.status.pausedByYou
        : conversationsCopy.rows.status.pausedBy(counterpartName);
    }
    return cause === "safety"
      ? conversationsCopy.rows.status.pausedForSafety
      : conversationsCopy.rows.status.pausedByProvider;
  });
  return labels.length === 0
    ? conversationsCopy.rows.status.paused
    : labels.join(conversationsCopy.rows.status.pauseCauseSeparator);
}

function threadStatus(
  thread: ThreadListItem["thread"],
  counterpartName: string,
  viewerId: string | undefined,
  waiting: boolean,
): {
  label: string;
  tone: "accent" | "warning" | "neutral" | null;
} {
  if (waiting) {
    return { label: conversationsCopy.rows.status.waiting, tone: "accent" };
  }
  if (thread.status === "paused") {
    return {
      label: pausedLabel(thread, counterpartName, viewerId),
      tone: "warning",
    };
  }
  if (thread.status === "closed") {
    return { label: conversationsCopy.rows.status.closed, tone: "neutral" };
  }
  return { label: conversationsCopy.rows.status.active, tone: null };
}

/**
 * The decision a waiting row leads with (Screen 7 → Thread row, Waiting). A decision that has
 * reached its expiry is already absent from a fresh read; the clock check keeps a row rendered
 * just before the expiry from still leading with a request that can no longer be decided
 * (Screen 7 → Thread row, Lapsed).
 */
function pendingDecisionFor(
  decision: PendingDecision | null,
  now: Date,
  locale: string,
): ThreadRowDecision | null {
  if (decision === null) return null;
  const expires = Date.parse(decision.expiresAt);
  if (!Number.isFinite(expires) || expires <= now.getTime()) return null;

  const expiry = formatRelative(decision.expiresAt, now, locale);
  return {
    description: decision.actionDescription,
    categoryLabel: approvalCategoryLabel(decision.actionCategory),
    costLabel:
      decision.costCents > 0
        ? formatCost(decision.costCents, locale, decision.currency)
        : null,
    expiresLabel:
      expiry.length === 0 ? null : conversationsCopy.rows.expires(expiry),
  };
}

function asSentence(text: string): string {
  return /[.!?]$/.test(text) ? text : `${text}.`;
}

/** The visible decision summary in one spoken sentence, for the row's accessible name. */
function spokenDecision(decision: ThreadRowDecision): string {
  const detail = [decision.categoryLabel, decision.costLabel, decision.expiresLabel]
    .filter((part): part is string => part !== null)
    .join(", ");
  return detail.length === 0
    ? asSentence(decision.description)
    : `${asSentence(decision.description)} ${detail}.`;
}

/**
 * Counterpart ids whose latest friendship was revoked (Screen 7 → Thread row, Ended). The list is
 * newest first, so the first friendship seen for a person is the one that governs the contact.
 */
export function revokedCounterparts(
  items: readonly {
    readonly friendship: { readonly status: string };
    readonly counterpart: { readonly id: string };
  }[],
): Set<string> {
  const seen = new Set<string>();
  const revoked = new Set<string>();
  for (const item of items) {
    if (seen.has(item.counterpart.id)) continue;
    seen.add(item.counterpart.id);
    if (item.friendship.status === "revoked") revoked.add(item.counterpart.id);
  }
  return revoked;
}

export interface ThreadRowOptions {
  /** The friendship was revoked, so the row reads as closed and opens the ended thread. */
  readonly ended?: boolean;
  /** The shadow opened the thread from a proposal, so the row marks it as spawned. */
  readonly spawnedLabel?: string;
}

/** One contract row projected into the presentation props both lists share. */
export function threadRowFor(
  item: ThreadListItem,
  now: Date,
  locale: string,
  viewerId?: string,
  options: ThreadRowOptions = {},
): ThreadRowData {
  const ownerShadow = item.thread.kind === "owner_shadow";
  const name =
    item.counterpart?.displayName ??
    (ownerShadow ? conversationsCopy.rows.ownShadow : conversationsCopy.rows.fallbackName);
  const ended = options.ended === true;
  // A former thread shows no pending decision, even if a stale approval was read with it.
  const decision = ended ? null : pendingDecisionFor(item.pendingDecision, now, locale);
  const status = ended
    ? { label: conversationsCopy.rows.status.closed, tone: "neutral" as const }
    : threadStatus(item.thread, name, viewerId, decision !== null);
  const preview = item.lastMessage?.message.body ?? conversationsCopy.rows.noMessage;
  const timeLabel = formatRelative(
    item.thread.lastMessageAt,
    now,
    locale,
    conversationsCopy.rows.unknownTime,
  );

  return {
    href: `/threads/${item.thread.id}`,
    name,
    preview,
    timeLabel,
    timeIso: item.thread.lastMessageAt,
    status: ended ? "closed" : item.thread.status,
    statusLabel: status.label,
    statusTone: status.tone,
    waiting: decision !== null,
    decision,
    spawnedLabel: options.spawnedLabel ?? null,
    ariaLabel:
      decision === null
        ? conversationsCopy.rows.open(name, status.label)
        : conversationsCopy.rows.openDecision(
            name,
            status.label,
            spokenDecision(decision),
          ),
  };
}

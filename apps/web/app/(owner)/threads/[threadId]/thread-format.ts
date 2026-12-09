/**
 * Pure presentation helpers for Screen 8.
 *
 * Dates, numbers, and currency go through the locale APIs branding.md names, and every failure code
 * maps to a screen-owned sentence so no provider message reaches the owner.
 */
import { fill, threadCopy } from "./thread-copy";
import type {
  Action,
  Approval,
  HoldCategory,
  HoldStatus,
  Message,
  ReportCategory,
  ReportStatus,
  SafeFailure,
  Shadow,
  ThreadDetail,
  UserReportCategory,
  UserSummary,
} from "./thread-types";

const CURRENCY_BY_LOCALE: Readonly<Record<string, string>> = {
  "en-US": "USD",
  "en-GB": "GBP",
};

/**
 * Formats in the owner's IANA zone so the server render and the hydrated client render agree.
 * `timeZone` comes from the C-001 User projection and is validated against the IANA database.
 */
function formatter(
  locale: string,
  timeZone: string,
  options: Intl.DateTimeFormatOptions,
): Intl.DateTimeFormat {
  try {
    return new Intl.DateTimeFormat(locale, { ...options, timeZone });
  } catch {
    // An unknown zone or locale must not blank the timestamp; the platform default is the fallback.
    return new Intl.DateTimeFormat(locale, options);
  }
}

export function formatMessageTime(iso: string, locale: string, timeZone: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return formatter(locale, timeZone, {
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

export function formatDateTime(iso: string, locale: string, timeZone: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return formatter(locale, timeZone, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/** The day separator inside a long thread, in the owner's zone. */
export function formatDay(iso: string, locale: string, timeZone: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return formatter(locale, timeZone, {
    weekday: "long",
    month: "short",
    day: "numeric",
  }).format(date);
}

/** A stable day key for grouping; the label comes from `formatDay`. */
export function dayKey(iso: string, timeZone: string): string {
  try {
    return new Intl.DateTimeFormat("en-CA", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      timeZone,
    }).format(new Date(iso));
  } catch {
    return iso.slice(0, 10);
  }
}

export function formatCost(costCents: number, locale: string): string {
  if (!Number.isFinite(costCents) || costCents <= 0) return threadCopy.approval.noCost;
  const currency = CURRENCY_BY_LOCALE[locale] ?? "USD";
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency,
  }).format(costCents / 100);
}

export function isApprovalExpired(approval: Approval, nowMs: number): boolean {
  if (approval.status !== "pending") return true;
  const expires = Date.parse(approval.expiresAt);
  return Number.isFinite(expires) && expires <= nowMs;
}

export function riskLabel(riskLevel: Action["riskLevel"]): string {
  switch (riskLevel) {
    case "low":
      return threadCopy.approval.riskLow;
    case "medium":
      return threadCopy.approval.riskMedium;
    case "high":
      return threadCopy.approval.riskHigh;
  }
}

export function riskTone(riskLevel: Action["riskLevel"]): "success" | "warning" | "danger" {
  switch (riskLevel) {
    case "low":
      return "success";
    case "medium":
      return "warning";
    case "high":
      return "danger";
  }
}

export function actionCategoryLabel(category: Action["category"]): string {
  return threadCopy.approval.categories[category];
}

export function holdCategoryLabel(category: HoldCategory | null): string {
  if (category === null) return threadCopy.messages.genericCategory;
  switch (category) {
    case "self_harm":
      return threadCopy.messages.selfHarm;
    case "violence":
      return threadCopy.messages.violence;
    case "sexual":
      return threadCopy.messages.sexual;
    case "coercion":
      return threadCopy.messages.coercion;
    case "unclassified":
      return threadCopy.messages.unclassified;
  }
}

/**
 * The classifier score is exposed only as a 0-to-1 severity on the hold; show it as a percentage so
 * the sender reads a risk level rather than a raw model score.
 */
export function formatSeverity(
  severity: number | null | undefined,
  locale: string,
): string {
  if (severity === null || severity === undefined || !Number.isFinite(severity)) {
    return threadCopy.messages.severityUnknown;
  }
  try {
    return new Intl.NumberFormat(locale, {
      style: "percent",
      maximumFractionDigits: 0,
    }).format(severity);
  } catch {
    return `${Math.round(severity * 100)}%`;
  }
}

export function holdStatusLabel(status: HoldStatus): string {
  switch (status) {
    case "held":
      return threadCopy.messages.held;
    case "blocked":
      return threadCopy.messages.blocked;
    case "cleared":
      return threadCopy.messages.cleared;
  }
}

/**
 * Labels every contract report class, including the system-only `safety` case the picker never
 * offers. `threadCopy.report.categories` carries one row per `ReportCategory`, so the generated
 * union and the label map cannot drift.
 */
export function reportCategoryLabel(category: ReportCategory): string {
  return threadCopy.report.categories[category];
}

export interface ReportStatusText {
  title: string;
  outcome: string;
  /** A closed case shows its resolution date; an open or triaged case does not (Screen 8). */
  closed: boolean;
}

/**
 * The outcome the reporter may see for each case state (FEAT-010, Screen 8 → Report status notice).
 * Wording matches the Settings reports section so one case reads the same in both places, and no
 * state exposes review detail or the other party's personal data.
 */
export function reportStatusText(status: ReportStatus): ReportStatusText {
  switch (status) {
    case "open":
      return {
        title: threadCopy.reportStatus.openTitle,
        outcome: threadCopy.reportStatus.openBody,
        closed: false,
      };
    case "triaged":
      return {
        title: threadCopy.reportStatus.triagedTitle,
        outcome: threadCopy.reportStatus.triagedBody,
        closed: false,
      };
    case "resolved":
      return {
        title: threadCopy.reportStatus.resolvedTitle,
        outcome: threadCopy.reportStatus.resolvedBody,
        closed: true,
      };
    case "dismissed":
      return {
        title: threadCopy.reportStatus.dismissedTitle,
        outcome: threadCopy.reportStatus.dismissedBody,
        closed: true,
      };
  }
}

/** The analytics taxonomy carries a subset of hold classes; a class outside it emits no event. */
export function reportCategoryForHold(category: HoldCategory): UserReportCategory | null {
  switch (category) {
    case "self_harm":
      return "self_harm";
    case "sexual":
      return "sexual";
    default:
      return null;
  }
}

export function failureMessage(failure: SafeFailure): string {
  switch (failure.code) {
    case "unauthenticated":
      return threadCopy.actions.signedOut;
    case "forbidden":
      return threadCopy.actions.forbidden;
    case "conflict":
      return threadCopy.actions.conflict;
    case "not_found":
      return threadCopy.actions.notFound;
    case "network":
    case "unavailable":
      return threadCopy.actions.offline;
    case "validation":
    case "bad_request":
      return threadCopy.actions.validation;
    case "rate_limited":
      return threadCopy.actions.rateLimited;
    default:
      return threadCopy.actions.generic;
  }
}

/** A client-generated key for C-001 idempotent writes, stable across a retry of one submission. */
export function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `key-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

/** Oldest first, so the latest message and the control after it sit at the end of the list. */
export function chronological(messages: readonly Message[]): Message[] {
  return [...messages].sort((first, second) => {
    const byTime = Date.parse(first.createdAt) - Date.parse(second.createdAt);
    return byTime !== 0 ? byTime : first.id.localeCompare(second.id);
  });
}

export interface ShadowProfileIdentity {
  isOwnerShadow: boolean;
  shadowName: string;
  ownerName: string;
}

/**
 * The shadow and the person it acts for, as Screen 8 → Shadow profile reads them: the counterpart's
 * shadow in a friend thread, the owner's own shadow in an owner-shadow conversation (FEAT-009).
 */
export function shadowProfileIdentity(
  thread: ThreadDetail,
  currentUserId: string,
): ShadowProfileIdentity {
  const isOwnerShadow = thread.thread.kind === "owner_shadow";
  const ownerId = isOwnerShadow
    ? currentUserId
    : thread.users.find((user) => user.id !== currentUserId)?.id;
  const ownerName =
    (ownerId === undefined
      ? undefined
      : displayNameForUser(ownerId, thread.users)) ??
    (isOwnerShadow ? threadCopy.header.unknownOwner : threadCopy.header.unknownFriend);
  const shadow = thread.shadows.find((candidate) => candidate.userId === ownerId);
  const shadowName =
    shadow?.name ??
    (isOwnerShadow
      ? threadCopy.header.yourShadow
      : fill(threadCopy.profile.shadowFallback, { name: ownerName }));
  return { isOwnerShadow, shadowName, ownerName };
}

export interface ConversationHeader {
  title: string;
  isOwnerShadow: boolean;
  counterpart: UserSummary | undefined;
}

/** The friend named by the app bar; an owner-shadow thread names the owner's own shadow. */
export function conversationHeader(
  thread: ThreadDetail,
  currentUserId: string,
): ConversationHeader {
  const isOwnerShadow = thread.thread.kind === "owner_shadow";
  if (isOwnerShadow) {
    return {
      title: thread.shadows[0]?.name ?? threadCopy.header.yourShadow,
      isOwnerShadow,
      counterpart: undefined,
    };
  }
  const counterpart = thread.users.find((user) => user.id !== currentUserId);
  return {
    title: counterpart?.displayName ?? threadCopy.header.unknownFriend,
    isOwnerShadow,
    counterpart,
  };
}

export function displayNameForUser(
  userId: string | undefined,
  users: readonly UserSummary[],
): string | undefined {
  if (userId === undefined) return undefined;
  return users.find((user) => user.id === userId)?.displayName;
}

export function ownerNameForShadow(
  shadow: Shadow | undefined,
  users: readonly UserSummary[],
): string | undefined {
  if (shadow === undefined) return undefined;
  return displayNameForUser(shadow.userId, users);
}

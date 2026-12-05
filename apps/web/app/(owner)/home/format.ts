/**
 * Time and selection helpers for Screens 6 and 7 (FEAT-004, FEAT-007).
 *
 * A thread row and an approval card show a relative time rather than a wall clock: the owner web
 * session has no time-zone field yet, and `Intl.RelativeTimeFormat` reads the same in every zone.
 */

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

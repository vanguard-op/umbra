/**
 * Digest projection helpers shared by Home's digest card and Screen 27 (FEAT-012).
 *
 * A digest item carries only its category, its target, and when the activity happened; every
 * display value is read live from the thread or action, so these helpers never build copy from
 * the digest itself. Times are formatted in the owner's zone, which is the zone the digest and
 * quiet window are evaluated in (schema.md, NFR-042).
 */
import type { components } from "./api/schema";

export type DigestRecord = components["schemas"]["DigestView"];
export type DigestItemRecord = components["schemas"]["DigestItem"];
export type DigestCategory = DigestItemRecord["category"];
export type DigestCounts = components["schemas"]["DigestCounts"];

/**
 * The order FEAT-012 fixes: waiting approvals lead, then resolved threads, executed actions, and
 * unfinished work. Within a category the API returns its own order (oldest first for approvals
 * and newest first for the rest), so the client never re-sorts rows.
 */
export const DIGEST_CATEGORY_ORDER: readonly DigestCategory[] = [
  "pending_approval",
  "resolved_thread",
  "executed_action",
  "unfinished",
];

const COUNT_KEY: Readonly<Record<DigestCategory, keyof DigestCounts>> = {
  pending_approval: "pendingApproval",
  resolved_thread: "resolvedThread",
  executed_action: "executedAction",
  unfinished: "unfinished",
};

export interface DigestGroup {
  readonly category: DigestCategory;
  readonly count: number;
  readonly items: readonly DigestItemRecord[];
}

/** Counts the digest's items once, so "more than 20" is decided by the rows it holds. */
export function digestItemCount(digest: DigestRecord): number {
  return digest.items.length;
}

/** Groups only the categories the digest holds, in the order FEAT-012 declares. */
export function digestGroups(digest: DigestRecord): DigestGroup[] {
  return DIGEST_CATEGORY_ORDER.flatMap((category) => {
    const items = digest.items.filter((item) => item.category === category);
    const count = Math.max(digest.counts[COUNT_KEY[category]], items.length);
    return count === 0 && items.length === 0 ? [] : [{ category, count, items }];
  });
}

/** The one route a digest item opens, or null when its target is gone (Screen 27 → Unavailable). */
export function digestItemHref(item: DigestItemRecord): string {
  return item.targetType === "thread"
    ? `/threads/${item.targetId}`
    : `/activity/${item.targetId}`;
}

interface ZonedParts {
  readonly year: number;
  readonly month: number;
  readonly day: number;
  readonly hour: number;
}

const PARTS_FORMATTERS = new Map<string, Intl.DateTimeFormat | null>();

function partsFormatter(timeZone: string): Intl.DateTimeFormat | null {
  const cached = PARTS_FORMATTERS.get(timeZone);
  if (cached !== undefined) return cached;
  let formatter: Intl.DateTimeFormat | null = null;
  try {
    formatter = new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      hourCycle: "h23",
    });
  } catch {
    formatter = null;
  }
  PARTS_FORMATTERS.set(timeZone, formatter);
  return formatter;
}

/** The owner's calendar day and wall-clock hour for an instant; an unknown zone falls back to UTC. */
function zonedParts(instant: Date, timeZone: string): ZonedParts {
  const formatter = partsFormatter(timeZone) ?? partsFormatter("Etc/UTC");
  if (formatter === null) {
    return {
      year: instant.getUTCFullYear(),
      month: instant.getUTCMonth() + 1,
      day: instant.getUTCDate(),
      hour: instant.getUTCHours(),
    };
  }
  const parts = formatter.formatToParts(instant);
  const read = (type: Intl.DateTimeFormatPartTypes): number => {
    const value = parts.find((part) => part.type === type)?.value;
    return value === undefined ? Number.NaN : Number(value);
  };
  return {
    year: read("year"),
    month: read("month"),
    day: read("day"),
    hour: read("hour"),
  };
}

function safeLocale(locale: string | undefined): string {
  if (locale === undefined || locale.length === 0) return "en-US";
  try {
    Intl.DateTimeFormat(locale);
    return locale;
  } catch {
    return "en-US";
  }
}

function instant(iso: string): Date | null {
  const time = Date.parse(iso);
  return Number.isFinite(time) ? new Date(time) : null;
}

function dateTimeLabel(
  value: string,
  locale: string | undefined,
  timeZone: string,
  options: Intl.DateTimeFormatOptions,
): string {
  const parsed = instant(value);
  if (parsed === null) return "";
  try {
    return new Intl.DateTimeFormat(safeLocale(locale), {
      timeZone,
      ...options,
    }).format(parsed);
  } catch {
    return new Intl.DateTimeFormat(safeLocale(locale), options).format(parsed);
  }
}

/** "Dec 8, 6:00 PM – Dec 9, 6:00 PM": the period the digest covers, in the owner's zone. */
export function formatDigestPeriod(
  digest: DigestRecord,
  locale: string | undefined,
  timeZone: string,
): string {
  const options: Intl.DateTimeFormatOptions = {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  };
  const start = dateTimeLabel(digest.periodStart, locale, timeZone, options);
  const end = dateTimeLabel(digest.periodEnd, locale, timeZone, options);
  if (start.length === 0 && end.length === 0) return "";
  if (start.length === 0) return end;
  if (end.length === 0) return start;
  return `${start} – ${end}`;
}

/** The short day a digest belongs to, for the earlier-digest selector. */
export function formatDigestDay(
  digest: DigestRecord,
  locale: string | undefined,
  timeZone: string,
): string {
  return dateTimeLabel(digest.periodEnd, locale, timeZone, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

/** When the digest was built, in the owner's zone. */
export function formatDigestBuiltAt(
  digest: DigestRecord,
  locale: string | undefined,
  timeZone: string,
): string {
  return dateTimeLabel(digest.generatedAt, locale, timeZone, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

const CLOCK = /^(\d{1,2}):(\d{2})$/u;

/** The quiet-window end as a wall-clock label; null when the preference names no valid time. */
export function formatQuietEnd(
  quietEnd: string | undefined,
  locale: string | undefined,
): string | null {
  if (quietEnd === undefined) return null;
  const match = CLOCK.exec(quietEnd.trim());
  if (match === null) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (hour > 23 || minute > 59) return null;
  try {
    return new Intl.DateTimeFormat(safeLocale(locale), {
      hour: "numeric",
      minute: "2-digit",
      timeZone: "UTC",
    }).format(new Date(Date.UTC(2020, 0, 1, hour, minute)));
  } catch {
    return `${hour.toString().padStart(2, "0")}:${match[2]}`;
  }
}

/**
 * Whether the current digest period produced no digest. A period with no activity builds no
 * digest (schema.md), so when the owner's digest hour has passed today and the newest digest
 * still ends on an earlier day, the screen shows the empty day beside that last digest.
 */
export function isDigestEmptyDay(
  latest: DigestRecord,
  now: Date,
  timeZone: string,
  digestHour: number,
): boolean {
  if (!Number.isFinite(digestHour)) return false;
  const hour = Math.min(23, Math.max(0, Math.trunc(digestHour)));
  const today = zonedParts(now, timeZone);
  if (!Number.isFinite(today.hour) || today.hour < hour) return false;

  const latestEnd = instant(latest.periodEnd);
  if (latestEnd === null) return false;
  const end = zonedParts(latestEnd, timeZone);
  const todayKey = today.year * 10_000 + today.month * 100 + today.day;
  const endKey = end.year * 10_000 + end.month * 100 + end.day;
  return endKey < todayKey;
}

export type WaitUnit = "minute" | "hour" | "day";

export interface WaitDuration {
  readonly value: number;
  readonly unit: WaitUnit;
}

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

/** How long a waiting approval has waited, in its largest whole unit; null for an invalid instant. */
export function waitDuration(occurredAt: string, now: Date): WaitDuration | null {
  const time = Date.parse(occurredAt);
  if (!Number.isFinite(time)) return null;
  const elapsed = Math.max(0, now.getTime() - time);
  if (elapsed < HOUR) {
    return { value: Math.floor(elapsed / MINUTE), unit: "minute" };
  }
  if (elapsed < 2 * DAY) {
    return { value: Math.floor(elapsed / HOUR), unit: "hour" };
  }
  return { value: Math.floor(elapsed / DAY), unit: "day" };
}

/** An approval waiting more than a day leads the digest and reads as stale (FEAT-012). */
export function isStaleApproval(occurredAt: string, now: Date): boolean {
  const time = Date.parse(occurredAt);
  return Number.isFinite(time) && now.getTime() - time > DAY;
}

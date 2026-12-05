/**
 * Small formatting helpers for Screens 9–11 and the invite consent route (FEAT-003).
 *
 * Dates go through `Intl` so both launch locales render the same instant the way their readers
 * expect. The invite expiry is a wall-clock day, not a relative duration: an owner deciding whether
 * to share a link needs the actual last day it works.
 */

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/u;

function safeLocale(locale: string | undefined): string {
  if (locale === undefined || locale.length === 0) return "en-US";
  try {
    Intl.DateTimeFormat(locale);
    return locale;
  } catch {
    return "en-US";
  }
}

/** Up to two initials for the avatar fallback; a blank name still yields one visible mark. */
export function initials(displayName: string): string {
  const words = displayName
    .trim()
    .split(/\s+/u)
    .filter((word) => word.length > 0);
  if (words.length === 0) return "?";
  return words
    .slice(0, 2)
    .map((word) => word.charAt(0).toLocaleUpperCase())
    .join("");
}

/** A short calendar date, with the year only when it differs from the reference year. */
export function formatDate(
  value: string,
  locale: string | undefined,
  now: Date = new Date(),
): string {
  const time = Date.parse(value);
  if (!Number.isFinite(time)) return "";
  const resolved = safeLocale(locale);
  const date = new Date(time);
  return new Intl.DateTimeFormat(resolved, {
    month: "short",
    day: "numeric",
    ...(date.getUTCFullYear() === now.getUTCFullYear() ? {} : { year: "numeric" }),
  }).format(date);
}

/** An invitation is expired at or after its `expiresAt` instant. */
export function isExpired(value: string, now: Date = new Date()): boolean {
  const time = Date.parse(value);
  return Number.isFinite(time) && time <= now.getTime();
}

/** The format the invite field and the email invite both accept (schema.md → Invite.invitedEmail). */
export function isValidEmail(value: string): boolean {
  const candidate = value.trim();
  return candidate.length > 0 && candidate.length <= 320 && EMAIL_PATTERN.test(candidate);
}

/** A client-generated key for C-001 idempotent writes, stable across a retry of one submission. */
export function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `key-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

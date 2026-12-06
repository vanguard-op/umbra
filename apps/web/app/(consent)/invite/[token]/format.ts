/**
 * Locale-aware date for the invitation's expiry (Screen 10; branding.md → Formats).
 *
 * The route is server-rendered, so one formatter keeps the consent page and its error states
 * reading the same date. An unparseable value is not shown as a date; the invite is treated as
 * invalid by the caller before this is reached.
 */
export function formatInviteExpiry(expiresAt: string): string {
  const date = new Date(expiresAt);
  if (Number.isNaN(date.getTime())) return expiresAt;
  return new Intl.DateTimeFormat(undefined, { dateStyle: "long" }).format(date);
}

/**
 * IANA time-zone options for Profile Setup (Screen 4, FEAT-001, User.timeZone).
 *
 * `schema.md` stores one IANA identifier on User, defaults a new account to `Etc/UTC`, and uses it
 * for the digest and quiet hours. The list comes from the runtime's IANA database so the selector
 * never drifts from the identifiers the gateway validates.
 */

export const DEFAULT_TIME_ZONE = "Etc/UTC";

/** C-001 and schema.md bound the identifier at 64 characters. */
const MAX_TIME_ZONE_LENGTH = 64;
const TIME_ZONE_PATTERN = /^[A-Za-z][A-Za-z0-9_+-]*(?:\/[A-Za-z0-9_+-]+)*$/u;

interface IntlWithSupportedValues {
  supportedValuesOf?: (key: "timeZone") => string[];
}

function supportedTimeZones(): string[] {
  const intl = Intl as unknown as IntlWithSupportedValues;
  try {
    return intl.supportedValuesOf?.("timeZone") ?? [];
  } catch {
    return [];
  }
}

/**
 * The selector options: the contract's default first, then every zone the runtime knows, with the
 * account's stored zone kept even when the runtime reports a different canonical list.
 */
export function timeZoneOptions(current?: string): string[] {
  const known = new Set(supportedTimeZones());
  known.add(DEFAULT_TIME_ZONE);
  if (current !== undefined && current.trim().length > 0) known.add(current.trim());

  const rest = [...known]
    .filter((zone) => zone !== DEFAULT_TIME_ZONE)
    .sort((a, b) => a.localeCompare(b, "en"));
  return [DEFAULT_TIME_ZONE, ...rest];
}

/** Validates a submitted identifier against the contract pattern and the IANA database. */
export function isValidTimeZone(value: string): boolean {
  if (value.length === 0 || value.length > MAX_TIME_ZONE_LENGTH) return false;
  if (!TIME_ZONE_PATTERN.test(value)) return false;
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: value });
    return true;
  } catch {
    return false;
  }
}

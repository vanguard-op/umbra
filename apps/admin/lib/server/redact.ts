/**
 * Key filter for application logs (C-002 sensitive fields; NFR-021).
 *
 * Message bodies, case detail, case notes, audit reasons, reporter references,
 * and account identity never enter application logs. The filter is a key
 * allowlist by exclusion: it removes the known sensitive keys at any depth and
 * leaves enumerations, identifiers, counts, and durations intact.
 */

const SENSITIVE_KEYS: ReadonlySet<string> = new Set([
  "body",
  "detail",
  "note",
  "notes",
  "reason",
  "email",
  "displayName",
  "name",
  "reporterRef",
  "reviewedBy",
  "reporter",
  "owner",
  "message",
  "messages",
  "reporterAccountDeleted",
]);

export type RedactedValue =
  | string
  | number
  | boolean
  | null
  | RedactedValue[]
  | { [key: string]: RedactedValue };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function redactValue(value: unknown, depth: number): RedactedValue {
  if (value === null) return null;
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return value;
  }
  if (depth > 6) return "[redacted]";
  if (Array.isArray(value)) {
    return value.map((item) => redactValue(item, depth + 1));
  }
  if (isRecord(value)) {
    const output: Record<string, RedactedValue> = {};
    for (const [key, item] of Object.entries(value)) {
      output[key] = SENSITIVE_KEYS.has(key) ? "[redacted]" : redactValue(item, depth + 1);
    }
    return output;
  }
  return "[redacted]";
}

/** Returns a log-safe copy of a structured record. */
export function redactForLog(record: Record<string, unknown>): Record<string, RedactedValue> {
  return redactValue(record, 0) as Record<string, RedactedValue>;
}

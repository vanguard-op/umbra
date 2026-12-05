/**
 * Privileged-write rules for the case screen (C-002; FEAT-011, FEAT-014).
 *
 * Shared by the server action and its presentation so the reason rule is one
 * function: a privileged write requires a non-empty reason of at most 500
 * characters, the bound the contract's `ReasonText` declares.
 */

export const REASON_MAX_LENGTH = 500;

export type ResolutionStatus = "resolved" | "dismissed";
export type HoldDecisionStatus = "cleared" | "blocked";

export type EnforcementFailureCode =
  | "reason_required"
  | "reason_too_long"
  | "forbidden"
  | "conflict"
  | "not_found"
  | "unavailable"
  | "network"
  | "failed";

export type EnforcementOutcome =
  | { ok: true }
  | { ok: false; code: EnforcementFailureCode };

/** Returns the trimmed reason, or null when it is empty or over the contract bound. */
export function normaliseReason(value: string): string | null {
  const reason = value.trim();
  if (reason.length === 0) return null;
  if (reason.length > REASON_MAX_LENGTH) return null;
  return reason;
}

export function isResolutionStatus(value: string): value is ResolutionStatus {
  return value === "resolved" || value === "dismissed";
}

export function isHoldDecisionStatus(value: string): value is HoldDecisionStatus {
  return value === "cleared" || value === "blocked";
}

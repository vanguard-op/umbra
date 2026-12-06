import type { components } from "../../../lib/api/schema";

import { settingsCopy } from "./copy";

export type PolicyRule = components["schemas"]["PolicyRule"];
export type PolicyScopeType = PolicyRule["scopeType"];
export type PolicyActionCategory = PolicyRule["actionCategory"];
export type PolicyDecision = PolicyRule["decision"];
export type ShadowMemory = components["schemas"]["ShadowMemory"];
export type MemoryKind = ShadowMemory["kind"];
export type MemoryStatus = ShadowMemory["status"];
export type Report = components["schemas"]["Report"];
export type ReportStatus = Report["status"];

export const POLICY_CATEGORIES: readonly PolicyActionCategory[] = [
  "messaging",
  "scheduling",
  "purchases",
  "data_sharing",
];

/**
 * The documented fallback when no rule matches (FEAT-005 acceptance criteria). The policy service
 * seeds these as account-wide rules; the card still shows them for a category whose default was
 * removed, and the resolver answers the same way.
 */
export const DEFAULT_DECISIONS: Readonly<Record<PolicyActionCategory, PolicyDecision>> = {
  messaging: "allow",
  scheduling: "allow",
  purchases: "ask",
  data_sharing: "block",
};

/** Scope precedence mirrored from the policy resolver: a narrower scope wins. */
const SCOPE_PRECEDENCE: Readonly<Record<PolicyScopeType, number>> = {
  relationship: 4,
  group: 3,
  category: 2,
  global: 1,
};

const CATEGORY_LABELS: Readonly<Record<PolicyActionCategory, string>> = {
  messaging: "Messaging",
  scheduling: "Scheduling",
  purchases: "Purchases",
  data_sharing: "Data sharing",
};

const DECISION_LABELS: Readonly<Record<PolicyDecision, string>> = {
  allow: "Allow",
  ask: "Ask first",
  block: "Block",
};

const MEMORY_KIND_LABELS: Readonly<Record<MemoryKind, string>> = {
  preference: "Preference",
  boundary: "Boundary",
  relationship: "Relationship",
  fact: "Fact",
};

const MEMORY_STATUS_LABELS: Readonly<Record<Exclude<MemoryStatus, "active" | "deleted">, string>> = {
  proposed: "Proposed",
  corrected: "Corrected",
};

const REPORT_CATEGORY_LABELS: Readonly<Record<Report["category"], string>> = {
  harassment: "Harassment",
  impersonation: "Impersonation",
  sexual: "Sexual content",
  self_harm: "Self-harm",
  spam: "Spam",
  privacy: "Privacy",
  safety: "Safety review",
};

export interface ScopeNames {
  friendships: Readonly<Record<string, string>>;
  groups: Readonly<Record<string, string>>;
}

/**
 * Treats a null as an absent optional field. C-001 models these as omitted, while the gateway's
 * projections can still carry an explicit null; a screen must not call a string method on it.
 */
export function optional<T>(value: T | null | undefined): T | undefined {
  return value === null || value === undefined ? undefined : value;
}

export function categoryLabel(category: PolicyActionCategory): string {
  return CATEGORY_LABELS[category];
}

export function decisionLabel(decision: PolicyDecision): string {
  return DECISION_LABELS[decision];
}

export function decisionTone(decision: PolicyDecision): "success" | "warning" | "danger" {
  if (decision === "allow") return "success";
  if (decision === "ask") return "warning";
  return "danger";
}

export function isPolicyCategory(value: string | undefined): value is PolicyActionCategory {
  return (
    value !== undefined &&
    (POLICY_CATEGORIES as readonly string[]).includes(value)
  );
}

/** The account-wide decision for one category, falling back to the documented default. */
export function defaultDecisionFor(
  rules: readonly PolicyRule[],
  category: PolicyActionCategory,
): PolicyDecision {
  const globalRule = rules.find(
    (rule) => rule.scopeType === "global" && rule.actionCategory === category,
  );
  return globalRule?.decision ?? DEFAULT_DECISIONS[category];
}

export function scopeLabel(rule: PolicyRule, names: ScopeNames): string {
  if (rule.scopeType === "global") return "Everyone";
  if (rule.scopeType === "category") return "This action only";
  const scopeId = optional(rule.scopeId);
  if (scopeId === undefined) return "Removed friend or group";
  const name =
    rule.scopeType === "group"
      ? names.groups[scopeId]
      : names.friendships[scopeId];
  if (name === undefined) return "Removed friend or group";
  return rule.scopeType === "group" ? `Group ${name}` : name;
}

export function formatSpend(cents: number, locale: string): string {
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(cents / 100);
}

export function formatDateTime(iso: string, locale: string, timeZone: string): string {
  try {
    return new Intl.DateTimeFormat(locale, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone,
    }).format(new Date(iso));
  } catch {
    return new Intl.DateTimeFormat(locale, {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "Etc/UTC",
    }).format(new Date(iso));
  }
}

/** A digest hour as the locale writes a wall-clock time, with no date attached. */
export function formatHour(hour: number, locale: string): string {
  const normalized = ((hour % 24) + 24) % 24;
  const moment = new Date(Date.UTC(2020, 0, 1, normalized));
  return new Intl.DateTimeFormat(locale, {
    hour: "numeric",
    minute: "2-digit",
    timeZone: "UTC",
  }).format(moment);
}

const CLOCK_PATTERN = /^([01]\d|2[0-3]):[0-5]\d$/u;

export function isValidClock(value: string): boolean {
  return CLOCK_PATTERN.test(value);
}

export type QuietState = "not-set" | "equal" | "overnight" | "daytime" | "invalid";

export interface QuietWindow {
  state: QuietState;
  /** "HH:MM–HH:MM", present when the window is complete and well-formed. */
  window?: string;
}

/**
 * Classifies a quiet-hours pair with the four states Screen 13 declares. A single empty field, a
 * malformed time, or mismatched emptiness is invalid; equal times carry no window (FEAT-005).
 */
export function quietWindow(start: string, end: string): QuietWindow {
  const startEmpty = start.trim().length === 0;
  const endEmpty = end.trim().length === 0;
  if (startEmpty && endEmpty) return { state: "not-set" };
  if (startEmpty || endEmpty) return { state: "invalid" };
  if (!isValidClock(start) || !isValidClock(end)) return { state: "invalid" };
  if (start === end) return { state: "equal" };
  return {
    state: start > end ? "overnight" : "daytime",
    window: `${start}–${end}`,
  };
}

export function formatRuleWindow(rule: PolicyRule): string | undefined {
  const start = optional(rule.quietStart);
  const end = optional(rule.quietEnd);
  if (start === undefined || end === undefined) return undefined;
  const window = quietWindow(start, end);
  if (window.state === "invalid" || window.state === "not-set" || window.state === "equal") {
    return undefined;
  }
  return window.window;
}

/** True when a narrower rule already exists for the same action category. */
export function moreSpecificRule(
  rules: readonly PolicyRule[],
  current: Pick<PolicyRule, "id" | "scopeType" | "actionCategory">,
): PolicyRule | undefined {
  const rank = SCOPE_PRECEDENCE[current.scopeType];
  return rules.find(
    (rule) =>
      rule.id !== current.id &&
      rule.actionCategory === current.actionCategory &&
      SCOPE_PRECEDENCE[rule.scopeType] > rank,
  );
}

export function memoryKindLabel(kind: MemoryKind): string {
  return MEMORY_KIND_LABELS[kind];
}

export function memoryStatusLabel(
  status: MemoryStatus,
): string | undefined {
  if (status === "active" || status === "deleted") return undefined;
  return MEMORY_STATUS_LABELS[status];
}

export function reportCategoryLabel(category: Report["category"]): string {
  return REPORT_CATEGORY_LABELS[category];
}

export function reportStatusLabel(status: ReportStatus): string {
  return settingsCopy.reports.status[status];
}

/** The reporter-facing outcome text for one case state (Screen 18 → Report row). */
export function reportOutcome(status: ReportStatus): string {
  return settingsCopy.reports.outcome[status];
}

export function reportStatusTone(
  status: ReportStatus,
): "neutral" | "accent" | "warning" | "success" {
  switch (status) {
    case "open":
      return "accent";
    case "triaged":
      return "warning";
    case "resolved":
      return "success";
    case "dismissed":
      return "neutral";
  }
}

export function memorySource(memory: ShadowMemory): {
  threadId?: string;
  messageId?: string;
} {
  return {
    ...(memory.sourceThreadId === undefined || memory.sourceThreadId === null
      ? {}
      : { threadId: memory.sourceThreadId }),
    ...(memory.sourceMessageId === undefined || memory.sourceMessageId === null
      ? {}
      : { messageId: memory.sourceMessageId }),
  };
}

const IANA_PATTERN = /^[A-Za-z][A-Za-z0-9_+-]*(\/[A-Za-z0-9_+-]+)*$/u;

/** Validates the contract's time-zone pattern and the runtime's IANA database. */
export function isValidTimeZone(value: string): boolean {
  if (value.length === 0 || value.length > 64 || !IANA_PATTERN.test(value)) return false;
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: value });
    return true;
  } catch {
    return false;
  }
}

/**
 * The complete IANA list for the Settings select. The platform list is the source; a runtime
 * without it still offers the owner's current zone and UTC.
 */
export function supportedTimeZones(current: string): string[] {
  let zones: string[] = [];
  try {
    zones = Intl.supportedValuesOf("timeZone");
  } catch {
    zones = [];
  }
  if (!zones.includes("Etc/UTC")) zones.push("Etc/UTC");
  if (!zones.includes(current)) zones.push(current);
  return [...new Set(zones)].sort((left, right) => left.localeCompare(right));
}

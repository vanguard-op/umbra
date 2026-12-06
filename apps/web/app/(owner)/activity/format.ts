/**
 * Presentation helpers for Screens 15 and 16 (FEAT-008, FEAT-012).
 *
 * Filters and sort order live in the URL, so the helpers that parse and rebuild them are pure and
 * shared by the server page and its view. Times and currency go through the locale APIs
 * branding.md names; an unparseable timestamp renders empty rather than "Invalid Date".
 */
import type { BadgeTone } from "../../../components/primitives";
import type { components } from "../../../lib/api/schema";

import { actionDetailCopy, actionLogCopy } from "./copy";

export type ActionRecord = components["schemas"]["Action"];
export type ActionStatus = ActionRecord["status"];
export type ActionCategory = ActionRecord["category"];
export type Approval = components["schemas"]["Approval"];

export type ActivityStatusFilter = "all" | "waiting" | "executed" | "failed" | "undone";
export type SortOrder = "newest" | "oldest";

export const ACTIVITY_STATUS_FILTERS: readonly ActivityStatusFilter[] = [
  "all",
  "waiting",
  "executed",
  "failed",
  "undone",
];

export const ACTIVITY_CATEGORIES: readonly ActionCategory[] = [
  "messaging",
  "scheduling",
  "purchase",
  "data_share",
];

const STATUS_FILTER_SET = new Set<string>(ACTIVITY_STATUS_FILTERS);
const CATEGORY_SET = new Set<string>(ACTIVITY_CATEGORIES);

/** The contract statuses each friendly filter selects (FEAT-008 → failed covers cancelled). */
export const STATUS_QUERY: Readonly<
  Record<Exclude<ActivityStatusFilter, "all">, readonly ActionStatus[]>
> = {
  waiting: ["proposed", "approved"],
  executed: ["executed"],
  failed: ["failed", "cancelled"],
  undone: ["undone"],
};

export function isStatusFilter(value: string | undefined): value is ActivityStatusFilter {
  return value !== undefined && STATUS_FILTER_SET.has(value);
}

export function isCategory(value: string | undefined): value is ActionCategory {
  return value !== undefined && CATEGORY_SET.has(value);
}

export function parseStatusFilter(value: string | undefined): ActivityStatusFilter {
  return isStatusFilter(value) ? value : "all";
}

export function parseCategory(value: string | undefined): ActionCategory | null {
  return isCategory(value) ? value : null;
}

export function parseSort(value: string | undefined): SortOrder {
  return value === "oldest" ? "oldest" : "newest";
}

/** Builds the path for a filter state; a changed filter drops the cursor and starts at the top. */
export function activityHref(query: {
  readonly status?: ActivityStatusFilter;
  readonly category?: ActionCategory | null;
  readonly sort?: SortOrder;
  readonly cursor?: string | null;
  readonly q?: string | null;
}): string {
  const params = new URLSearchParams();
  if (query.status !== undefined && query.status !== "all") {
    params.set("status", query.status);
  }
  if (query.category !== undefined && query.category !== null) {
    params.set("category", query.category);
  }
  if (query.sort !== undefined && query.sort !== "newest") {
    params.set("sort", query.sort);
  }
  if (query.cursor !== undefined && query.cursor !== null && query.cursor.length > 0) {
    params.set("cursor", query.cursor);
  }
  const q = query.q?.trim();
  if (q !== undefined && q.length > 0) {
    params.set("q", q);
  }
  const search = params.toString();
  return search.length === 0 ? "/activity" : `/activity?${search}`;
}

function actionTime(action: ActionRecord): number {
  const value = Date.parse(action.executedAt ?? action.createdAt);
  return Number.isFinite(value) ? value : 0;
}

/** Newest first, or the reverse; the screen always orders by when the action last changed. */
export function sortActions<T extends ActionRecord>(
  items: readonly T[],
  sort: SortOrder,
): T[] {
  const direction = sort === "oldest" ? 1 : -1;
  return [...items].sort(
    (first, second) => direction * (actionTime(first) - actionTime(second)),
  );
}

export function statusLabel(status: ActionStatus): string {
  return actionLogCopy.status[status];
}

export function statusTone(status: ActionStatus): BadgeTone {
  switch (status) {
    case "executed":
      return "success";
    case "failed":
    case "denied":
      return "danger";
    case "proposed":
      return "warning";
    case "approved":
      return "accent";
    case "undone":
    case "cancelled":
      return "neutral";
  }
}

export function riskLabel(riskLevel: ActionRecord["riskLevel"]): string {
  return actionLogCopy.risk[riskLevel];
}

export function riskTone(riskLevel: ActionRecord["riskLevel"]): BadgeTone {
  switch (riskLevel) {
    case "low":
      return "success";
    case "medium":
      return "warning";
    case "high":
      return "danger";
  }
}

export function categoryLabel(category: ActionCategory): string {
  return actionLogCopy.categories[category];
}

export function serviceLabel(service: ActionRecord["targetService"]): string {
  return actionLogCopy.services[service];
}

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

export function formatActionDateTime(
  iso: string,
  locale: string,
  timeZone: string,
): string {
  const time = Date.parse(iso);
  if (!Number.isFinite(time)) return "";
  return formatter(locale, timeZone, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(time));
}

const CURRENCY_BY_LOCALE: Readonly<Record<string, string>> = {
  "en-US": "USD",
  "en-GB": "GBP",
};

export function formatActionCost(costCents: number, locale: string): string {
  if (!Number.isFinite(costCents) || costCents <= 0) return actionLogCopy.noCost;
  const currency = CURRENCY_BY_LOCALE[locale] ?? "USD";
  try {
    return new Intl.NumberFormat(locale, { style: "currency", currency }).format(
      costCents / 100,
    );
  } catch {
    return `${currency} ${(costCents / 100).toFixed(2)}`;
  }
}

/** One action projected into the presentation shape both the feature block and rows share. */
export interface ActionRowData {
  readonly id: string;
  readonly href: string;
  readonly description: string;
  readonly categoryLabel: string;
  readonly serviceLabel: string;
  readonly riskLabel: string;
  readonly riskTone: BadgeTone;
  readonly statusLabel: string;
  readonly statusTone: BadgeTone;
  readonly costLabel: string;
  readonly timeLabel: string;
  readonly timeIso: string;
}

export function actionRowFor(
  action: ActionRecord,
  locale: string,
  timeZone: string,
): ActionRowData {
  const timeIso = action.executedAt ?? action.createdAt;
  return {
    id: action.id,
    href: `/activity/${action.id}`,
    description: action.description,
    categoryLabel: categoryLabel(action.category),
    serviceLabel: serviceLabel(action.targetService),
    riskLabel: riskLabel(action.riskLevel),
    riskTone: riskTone(action.riskLevel),
    statusLabel: statusLabel(action.status),
    statusTone: statusTone(action.status),
    costLabel: formatActionCost(action.costCents, locale),
    timeLabel: formatActionDateTime(timeIso, locale, timeZone),
    timeIso,
  };
}

export function approvalStatusLabel(status: Approval["status"]): string {
  return actionDetailCopy.policy.status[status];
}

export function approvalStatusTone(status: Approval["status"]): BadgeTone {
  switch (status) {
    case "approved":
      return "success";
    case "denied":
      return "danger";
    case "expired":
      return "neutral";
    case "pending":
      return "warning";
  }
}

/** Approvals newest decision first, with an undecided request falling back to its creation time. */
export function sortApprovals(approvals: readonly Approval[]): Approval[] {
  return [...approvals].sort((first, second) => {
    const firstTime = Date.parse(first.decidedAt ?? first.createdAt);
    const secondTime = Date.parse(second.decidedAt ?? second.createdAt);
    return (Number.isFinite(secondTime) ? secondTime : 0) - (Number.isFinite(firstTime) ? firstTime : 0);
  });
}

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

/**
 * The Action entity as it travels on the wire.
 *
 * C-001 projects `Action.json` directly, so openapi-typescript also emits the schema's `$defs`
 * block as if it were a required instance property. `$defs` is a JSON Schema keyword the API never
 * serialises, so the projection drops it while keeping every property the contract defines.
 */
export type ActionRecord = Omit<components["schemas"]["Action"], "$defs">;
export type ActionStatus = ActionRecord["status"];
export type ActionCategory = ActionRecord["category"];
export type ActionParameters = ActionRecord["parameters"];
export type ActionVersion = ActionRecord["versions"][number];
export type PurchaseParameters = Extract<ActionParameters, { merchant: string }>;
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
  waiting: ["proposed", "approved", "authenticating"],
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

/**
 * The date ranges Screen 15 offers (Screen 15 → Date range filter, FEAT-008).
 *
 * A preset is stored in the URL by name and resolved to calendar days on every request, so "today"
 * still means today after a reload or a bookmark. A custom range stores its two calendar dates, not
 * the instants they resolve to, for the same reason.
 */
export type ActivityRangePreset = "all" | "today" | "7d" | "30d" | "custom";

export const ACTIVITY_RANGE_PRESETS: readonly Exclude<ActivityRangePreset, "all" | "custom">[] = [
  "today",
  "7d",
  "30d",
];

export interface ActivityRange {
  readonly preset: ActivityRangePreset;
  /** Custom lower bound as a plain calendar date; null when a preset owns the bound. */
  readonly from: string | null;
  /** Custom upper bound as a plain calendar date; null when a preset owns the bound. */
  readonly to: string | null;
}

export const NO_ACTIVITY_RANGE: ActivityRange = { preset: "all", from: null, to: null };

interface CalendarDate {
  readonly year: number;
  readonly month: number;
  readonly day: number;
}

const CALENDAR_DATE = /^(\d{4})-(\d{2})-(\d{2})$/u;

/** A date input yields a calendar date, never an instant; a value that is not a real date is dropped. */
function calendarDate(value: string): CalendarDate | null {
  const match = CALENDAR_DATE.exec(value.trim());
  if (match === null) return null;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (
    probe.getUTCFullYear() !== year ||
    probe.getUTCMonth() !== month - 1 ||
    probe.getUTCDate() !== day
  ) {
    return null;
  }
  return { year, month, day };
}

/** Reads one URL date parameter; undefined and malformed values both mean "no bound". */
export function parseCalendarDate(value: string | undefined): string | null {
  if (value === undefined) return null;
  return calendarDate(value) === null ? null : value.trim();
}

export function parseRange(
  preset: string | undefined,
  from: string | undefined,
  to: string | undefined,
): ActivityRange {
  if (preset === "today" || preset === "7d" || preset === "30d") {
    return { preset, from: null, to: null };
  }
  const start = parseCalendarDate(from);
  const end = parseCalendarDate(to);
  // A hand-edited URL may carry dates without the preset; treat them as the custom range they are.
  // An explicitly chosen custom range with no dates yet stays custom: the form is then empty, the
  // list is unbounded, and the owner is one submission away from a range.
  if (preset !== "custom" && start === null && end === null) return NO_ACTIVITY_RANGE;
  return { preset: "custom", from: start, to: end };
}

/** Builds the path for a filter state; a changed filter drops the cursor and starts at the top. */
export function activityHref(query: {
  readonly status?: ActivityStatusFilter;
  readonly category?: ActionCategory | null;
  readonly sort?: SortOrder;
  readonly range?: ActivityRange;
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
  if (query.range !== undefined && query.range.preset !== "all") {
    params.set("range", query.range.preset);
    if (query.range.preset === "custom") {
      if (query.range.from !== null) params.set("from", query.range.from);
      if (query.range.to !== null) params.set("to", query.range.to);
    }
  }
  const q = query.q?.trim();
  if (q !== undefined && q.length > 0) {
    params.set("q", q);
  }
  if (query.cursor !== undefined && query.cursor !== null && query.cursor.length > 0) {
    params.set("cursor", query.cursor);
  }
  const search = params.toString();
  return search.length === 0 ? "/activity" : `/activity?${search}`;
}

interface WallClock extends CalendarDate {
  readonly hour: number;
  readonly minute: number;
  readonly second: number;
}

const zoneFormatters = new Map<string, Intl.DateTimeFormat | null>();

/**
 * One formatter per zone for the wall-clock reads below. An unknown zone resolves to null so the
 * screen falls back to UTC instead of failing: a bad stored zone must not blank the action log.
 */
function zoneFormatter(timeZone: string): Intl.DateTimeFormat | null {
  const cached = zoneFormatters.get(timeZone);
  if (cached !== undefined) return cached;
  let formatter: Intl.DateTimeFormat | null = null;
  try {
    formatter = new Intl.DateTimeFormat("en-US", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hourCycle: "h23",
    });
  } catch {
    formatter = null;
  }
  zoneFormatters.set(timeZone, formatter);
  return formatter;
}

/** The owner's wall clock at one instant, so a range day is the day the owner is living in. */
function wallClock(instant: Date, timeZone: string): WallClock | null {
  const formatter = zoneFormatter(timeZone);
  if (formatter === null) return null;
  const fields = new Map<string, number>();
  for (const part of formatter.formatToParts(instant)) {
    if (part.type === "literal") continue;
    fields.set(part.type, Number(part.value));
  }
  const year = fields.get("year");
  const month = fields.get("month");
  const day = fields.get("day");
  const hour = fields.get("hour");
  const minute = fields.get("minute");
  const second = fields.get("second");
  if (
    year === undefined ||
    month === undefined ||
    day === undefined ||
    hour === undefined ||
    minute === undefined ||
    second === undefined
  ) {
    return null;
  }
  return { year, month, day, hour, minute, second };
}

/** How far the zone's wall clock runs ahead of UTC at one instant, in milliseconds. */
function zoneOffsetMs(instant: Date, timeZone: string): number {
  const wall = wallClock(instant, timeZone);
  if (wall === null) return 0;
  const wallAsUtc = Date.UTC(
    wall.year,
    wall.month - 1,
    wall.day,
    wall.hour,
    wall.minute,
    wall.second,
  );
  const instantAtSecond = Math.floor(instant.getTime() / 1000) * 1000;
  return wallAsUtc - instantAtSecond;
}

/** The UTC instant the owner's local day begins. Two passes settle the offset across a DST change. */
function startOfDay(date: CalendarDate, timeZone: string): Date {
  const wallAsUtc = Date.UTC(date.year, date.month - 1, date.day);
  let instant = wallAsUtc;
  for (let pass = 0; pass < 2; pass += 1) {
    instant = wallAsUtc - zoneOffsetMs(new Date(instant), timeZone);
  }
  return new Date(instant);
}

function shiftDays(date: CalendarDate, days: number): CalendarDate {
  const shifted = new Date(Date.UTC(date.year, date.month - 1, date.day + days));
  return {
    year: shifted.getUTCFullYear(),
    month: shifted.getUTCMonth() + 1,
    day: shifted.getUTCDate(),
  };
}

/** The last millisecond the owner's local day holds; C-001's `to` is an inclusive bound. */
function endOfDay(date: CalendarDate, timeZone: string): Date {
  return new Date(startOfDay(shiftDays(date, 1), timeZone).getTime() - 1);
}

/** Whether a range narrows the list: a preset always does; a custom range once it carries a date. */
export function isRangeApplied(range: ActivityRange): boolean {
  if (range.preset === "all") return false;
  if (range.preset === "custom") return range.from !== null || range.to !== null;
  return true;
}

export interface ActivityRangeBounds {
  readonly from?: string;
  readonly to?: string;
}

/**
 * Resolves a range to the `from`/`to` bounds C-001's listActions accepts, inclusive on both ends.
 *
 * Presets count calendar days in the owner's zone, so "Last 7 days" holds today and the six days
 * before it rather than a rolling 168 hours. A null result means no date bound at all.
 */
export function rangeBounds(
  range: ActivityRange,
  now: Date,
  timeZone: string,
): ActivityRangeBounds | null {
  if (range.preset === "all") return null;

  if (range.preset === "custom") {
    const start = range.from === null ? null : calendarDate(range.from);
    const end = range.to === null ? null : calendarDate(range.to);
    const bounds: { from?: string; to?: string } = {};
    if (start !== null) bounds.from = startOfDay(start, timeZone).toISOString();
    if (end !== null) bounds.to = endOfDay(end, timeZone).toISOString();
    return bounds.from === undefined && bounds.to === undefined ? null : bounds;
  }

  const today: WallClock = wallClock(now, timeZone) ?? {
    year: now.getUTCFullYear(),
    month: now.getUTCMonth() + 1,
    day: now.getUTCDate(),
    hour: now.getUTCHours(),
    minute: now.getUTCMinutes(),
    second: now.getUTCSeconds(),
  };
  const days =
    range.preset === "today" ? 0 : range.preset === "30d" ? 29 : 6;
  return {
    from: startOfDay(shiftDays(today, -days), timeZone).toISOString(),
    to: endOfDay(today, timeZone).toISOString(),
  };
}

/** One calendar date in the owner's locale; the value is a date, so it is formatted in UTC. */
export function formatCalendarDate(value: string, locale: string): string {
  const date = calendarDate(value);
  if (date === null) return value;
  const noonUtc = new Date(Date.UTC(date.year, date.month - 1, date.day, 12));
  try {
    return new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC" }).format(
      noonUtc,
    );
  } catch {
    return new Intl.DateTimeFormat("en-US", { dateStyle: "medium", timeZone: "UTC" }).format(
      noonUtc,
    );
  }
}

/**
 * Names the applied range the way the no-match state reads it back (Screen 15 → No matches):
 * "today", "in the last 7 days", "between 1 Dec 2026 and 6 Dec 2026". Null when no range applies.
 */
export function rangeDescription(range: ActivityRange, locale: string): string | null {
  switch (range.preset) {
    case "all":
      return null;
    case "today":
      return actionLogCopy.ranges.today;
    case "7d":
      return actionLogCopy.ranges.sevenDays;
    case "30d":
      return actionLogCopy.ranges.thirtyDays;
    case "custom": {
      const from = range.from === null ? null : formatCalendarDate(range.from, locale);
      const to = range.to === null ? null : formatCalendarDate(range.to, locale);
      if (from !== null && to !== null) return actionLogCopy.ranges.between(from, to);
      if (from !== null) return actionLogCopy.ranges.since(from);
      if (to !== null) return actionLogCopy.ranges.until(to);
      return null;
    }
  }
}

/** The contract statuses one friendly status filter selects (FEAT-008: failed covers cancelled). */
export function statusQueryFor(filter: ActivityStatusFilter): ActionStatus[] | undefined {
  if (filter === "all") return undefined;
  return [...STATUS_QUERY[filter]];
}

export interface ActionListQuery {
  limit: number;
  cursor?: string;
  status?: ActionStatus[];
  category?: ActionCategory;
  from?: string;
  to?: string;
}

/**
 * Assembles the C-001 `listActions` query for one filter state, so the range the URL describes is
 * the range the list is asked for (Screen 15 → Date range filter, FEAT-008).
 */
export function actionListQuery(
  filters: {
    readonly statusFilter: ActivityStatusFilter;
    readonly category: ActionCategory | null;
    readonly range: ActivityRange;
  },
  options: {
    readonly now: Date;
    readonly timeZone: string;
    readonly cursor?: string | null;
  },
): ActionListQuery {
  const query: ActionListQuery = { limit: 50 };
  if (options.cursor !== undefined && options.cursor !== null) query.cursor = options.cursor;
  const status = statusQueryFor(filters.statusFilter);
  if (status !== undefined) query.status = status;
  if (filters.category !== null) query.category = filters.category;
  const bounds = rangeBounds(filters.range, options.now, options.timeZone);
  if (bounds?.from !== undefined) query.from = bounds.from;
  if (bounds?.to !== undefined) query.to = bounds.to;
  return query;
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
    case "authenticating":
      return "warning";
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

function minorUnitDigits(locale: string, currency: string): number {
  try {
    return (
      new Intl.NumberFormat(locale, { style: "currency", currency }).resolvedOptions()
        .maximumFractionDigits ?? 2
    );
  } catch {
    return 2;
  }
}

/**
 * Formats an amount held in the currency's minor unit (Action.costCents, PurchaseParameters).
 * A zero-decimal currency such as JPY divides by one, not one hundred, so the amount never shifts
 * by two orders of magnitude.
 */
export function formatMoney(
  amountCents: number,
  currency: string,
  locale: string,
): string {
  const digits = minorUnitDigits(locale, currency);
  const amount = amountCents / 10 ** digits;
  try {
    return new Intl.NumberFormat(locale, { style: "currency", currency }).format(amount);
  } catch {
    return `${currency} ${amount.toFixed(digits)}`;
  }
}

export function formatActionCost(
  costCents: number,
  locale: string,
  currency?: string,
): string {
  if (!Number.isFinite(costCents) || costCents <= 0) return actionLogCopy.noCost;
  return formatMoney(costCents, currency ?? CURRENCY_BY_LOCALE[locale] ?? "USD", locale);
}

/** Whether the category payload is the purchase shape; the union carries no discriminant. */
export function isPurchaseParameters(
  parameters: ActionParameters | null | undefined,
): parameters is PurchaseParameters {
  return parameters != null && "merchant" in parameters;
}

/** A purchase carries its own ISO 4217 code; every other category uses the owner's currency. */
export function actionCurrency(action: ActionRecord, locale: string): string {
  if (isPurchaseParameters(action.parameters)) return action.parameters.currency;
  return CURRENCY_BY_LOCALE[locale] ?? "USD";
}

export function versionCurrency(version: ActionVersion, locale: string): string {
  if (isPurchaseParameters(version.parameters)) return version.parameters.currency;
  return CURRENCY_BY_LOCALE[locale] ?? "USD";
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
  /** True when the owner edited the plan before approving it (Action.versions). */
  readonly edited: boolean;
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
    costLabel: formatActionCost(
      action.costCents,
      locale,
      actionCurrency(action, locale),
    ),
    timeLabel: formatActionDateTime(timeIso, locale, timeZone),
    timeIso,
    edited: isEdited(action),
  };
}

/** A second version exists only when the owner changed the plan before approving (FEAT-008). */
export function isEdited(action: ActionRecord): boolean {
  return Array.isArray(action.versions) && action.versions.length > 1;
}

export function versionLabel(version: ActionVersion): string {
  return version.source === "approved"
    ? actionDetailCopy.versions.approved
    : actionDetailCopy.versions.proposed;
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

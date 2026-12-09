/**
 * Screen 27 presentation helpers (FEAT-012, Flow 11).
 *
 * A digest item names only its target, so every row is projected from the live Thread or Action
 * read beside it. This module joins the two and formats the period, the moment the activity
 * happened, and how long a waiting approval has waited. Copy stays in `copy.ts`.
 */
import type { components } from "../../../lib/api/schema";
import {
  digestItemHref,
  formatDigestBuiltAt,
  formatDigestDay,
  formatDigestPeriod,
  waitDuration,
  type DigestCategory,
  type DigestItemRecord,
} from "../../../lib/digest";

import { digestCopy } from "./copy";

type ActionRecord = components["schemas"]["Action"];
export type ThreadDetail = components["schemas"]["ThreadDetail"];

export type DigestTarget =
  | { readonly kind: "thread"; readonly detail: ThreadDetail }
  | { readonly kind: "action"; readonly action: ActionRecord }
  | { readonly kind: "unavailable" };

export interface DigestRowView {
  readonly id: string;
  readonly href: string | null;
  readonly headline: string;
  readonly detail: string | null;
  readonly timeLabel: string;
  readonly timeIso: string;
  readonly waitLabel: string | null;
  readonly stale: boolean;
  readonly unavailable: boolean;
  readonly openLabel: string;
}

export interface DigestGroupView {
  readonly category: DigestCategory;
  readonly label: string;
  readonly count: number;
  readonly rows: readonly DigestRowView[];
}

export interface DigestEarlierView {
  readonly id: string;
  readonly href: string;
  readonly label: string;
  readonly builtLabel: string;
  readonly selected: boolean;
}

const SECOND = 1_000;
const MINUTE = 60 * SECOND;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const STALE_AFTER = DAY;

function safeLocale(locale: string | undefined): string {
  if (locale === undefined || locale.length === 0) return "en-US";
  try {
    Intl.DateTimeFormat(locale);
    return locale;
  } catch {
    return "en-US";
  }
}

/** Relative time for an item's moment; the period is at most a day old, so this stays readable. */
function relativeTime(
  value: string,
  now: Date,
  locale: string | undefined,
): string {
  const time = Date.parse(value);
  if (!Number.isFinite(time)) return "";
  const resolved = safeLocale(locale);
  const difference = time - now.getTime();
  const magnitude = Math.abs(difference);
  const relative = new Intl.RelativeTimeFormat(resolved, { numeric: "auto" });
  if (magnitude < MINUTE) return relative.format(Math.round(difference / SECOND), "second");
  if (magnitude < HOUR) return relative.format(Math.round(difference / MINUTE), "minute");
  if (magnitude < DAY) return relative.format(Math.round(difference / HOUR), "hour");
  return relative.format(Math.round(difference / DAY), "day");
}

function waitLabel(
  occurredAt: string,
  now: Date,
  locale: string | undefined,
): string | null {
  const duration = waitDuration(occurredAt, now);
  if (duration === null) return null;
  const label = new Intl.NumberFormat(safeLocale(locale), {
    style: "unit",
    unit: duration.unit,
    unitDisplay: "long",
  }).format(duration.value);
  return digestCopy.rows.waited(label);
}

function actionStatusLabel(status: ActionRecord["status"]): string {
  return digestCopy.actionStatus[status];
}

function threadStatusLabel(status: ThreadDetail["thread"]["status"]): string {
  return digestCopy.threadStatus[status];
}

function serviceLabel(service: ActionRecord["targetService"]): string {
  return digestCopy.services[service];
}

function counterpartName(
  detail: ThreadDetail,
  viewerId: string | undefined,
): string | null {
  const counterpart = detail.users.find((user) => user.id !== viewerId);
  if (counterpart !== undefined) return counterpart.displayName;
  return detail.thread.kind === "owner_shadow" ? digestCopy.rows.ownShadow : null;
}

function threadRow(
  item: DigestItemRecord,
  detail: ThreadDetail,
  viewerId: string | undefined,
  now: Date,
  locale: string | undefined,
): DigestRowView {
  const name = counterpartName(detail, viewerId);
  const status = threadStatusLabel(detail.thread.status);
  const headline = name ?? digestCopy.rows.unknownThread;
  return {
    id: item.id,
    href: digestItemHref(item),
    headline,
    detail: status,
    timeLabel: relativeTime(item.occurredAt, now, locale),
    timeIso: item.occurredAt,
    waitLabel: null,
    stale: false,
    unavailable: false,
    openLabel:
      name === null
        ? digestCopy.rows.openThreadFallback
        : digestCopy.rows.openThread(name, status),
  };
}

function actionRow(
  item: DigestItemRecord,
  action: ActionRecord,
  now: Date,
  locale: string | undefined,
): DigestRowView {
  const result = actionStatusLabel(action.status);
  const resultDetail =
    action.status === "failed" && action.failureReason !== undefined
      ? digestCopy.rows.failedResult(action.failureReason)
      : digestCopy.rows.actionResult(serviceLabel(action.targetService), result);
  const waiting = item.category === "pending_approval";
  return {
    id: item.id,
    href: digestItemHref(item),
    headline: action.description,
    detail: resultDetail,
    timeLabel: relativeTime(item.occurredAt, now, locale),
    timeIso: item.occurredAt,
    waitLabel: waiting ? waitLabel(item.occurredAt, now, locale) : null,
    stale: waiting && now.getTime() - Date.parse(item.occurredAt) > STALE_AFTER,
    unavailable: false,
    openLabel: digestCopy.rows.openAction(result, action.description),
  };
}

/** Joins one digest item with the live target the page read for it. */
export function digestRowFor(
  item: DigestItemRecord,
  target: DigestTarget,
  input: {
    readonly viewerId: string | undefined;
    readonly now: Date;
    readonly locale: string | undefined;
  },
): DigestRowView {
  if (target.kind === "thread") {
    return threadRow(item, target.detail, input.viewerId, input.now, input.locale);
  }
  if (target.kind === "action") {
    return actionRow(item, target.action, input.now, input.locale);
  }
  return {
    id: item.id,
    href: null,
    headline: digestCopy.rows.unavailable,
    detail: null,
    timeLabel: relativeTime(item.occurredAt, input.now, input.locale),
    timeIso: item.occurredAt,
    waitLabel: null,
    stale: false,
    unavailable: true,
    openLabel: digestCopy.rows.unavailable,
  };
}

/** The period heading, built time, and earlier-digest labels for one digest. */
export function digestHeaderLabels(
  digest: components["schemas"]["DigestView"],
  locale: string | undefined,
  timeZone: string,
): { readonly period: string; readonly built: string } {
  return {
    period: formatDigestPeriod(digest, locale, timeZone),
    built: digestCopy.period.built(formatDigestBuiltAt(digest, locale, timeZone)),
  };
}

export function earlierDigestFor(
  digest: components["schemas"]["DigestView"],
  locale: string | undefined,
  timeZone: string,
  selectedId: string | null,
): DigestEarlierView {
  const label = formatDigestDay(digest, locale, timeZone);
  return {
    id: digest.id,
    href: `/digest?digest=${encodeURIComponent(digest.id)}`,
    label,
    builtLabel: formatDigestBuiltAt(digest, locale, timeZone),
    selected: digest.id === selectedId,
  };
}

export function categoryLabel(category: DigestCategory): string {
  return digestCopy.categories[category];
}

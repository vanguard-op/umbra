import Link from "next/link";

import {
  Alert,
  Badge,
  ButtonLink,
  Card,
  EmptyState,
  Icon,
  focusRing,
} from "../../../components/primitives";
import { cx } from "../../../lib/cn";

import { digestCopy } from "./copy";
import { DigestTelemetry } from "./digest-telemetry";
import type { DigestEarlierView, DigestGroupView, DigestRowView } from "./format";
import { OfflineNotice, RetryButton } from "../home/notices";
import { RetryDigest } from "./retry-digest";
import type { DigestRetryResult } from "./actions";

export interface DigestViewProps {
  readonly status: "ready" | "empty" | "failed" | "error";
  readonly period: string | null;
  readonly built: string | null;
  readonly groups: readonly DigestGroupView[];
  readonly totalItems: number;
  readonly held: boolean;
  readonly heldResumeLabel: string | null;
  readonly emptyDay: boolean;
  readonly earlier: readonly DigestEarlierView[];
  /** True when an earlier digest is open, so the latest digest stays one tap away. */
  readonly olderSelected: boolean;
  readonly empty: {
    readonly nextHourLabel: string | null;
    readonly enabled: boolean;
  } | null;
  readonly digestHour: number | null;
  readonly onRetry: () => Promise<DigestRetryResult>;
}

function DigestHeader() {
  return (
    <header className="flex flex-col gap-5">
      <Link
        href="/home"
        className={cx(
          "inline-flex min-h-button-height w-fit items-center gap-2 rounded-md pr-3 text-label text-text-secondary transition-colors duration-150 motion-reduce:transition-none hover:text-text-primary",
          focusRing,
        )}
      >
        <Icon name="chevron-left" size="sm" />
        {digestCopy.back}
      </Link>
      <div className="flex flex-col gap-2">
        <h1 className="font-display text-display-2 text-text-primary">{digestCopy.title}</h1>
        <p className="max-w-2xl text-body-lg text-text-secondary">{digestCopy.intro}</p>
      </div>
    </header>
  );
}

function PeriodHeading({
  period,
  built,
}: {
  readonly period: string;
  readonly built: string;
}) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
      <div className="flex flex-col gap-1">
        <p className="font-mono text-caption text-text-secondary">{digestCopy.period.label}</p>
        <h2 className="font-display text-heading-1 text-text-primary">{period}</h2>
      </div>
      <p className="font-mono text-caption text-text-secondary">{built}</p>
    </div>
  );
}

function Tag({ children, tone = "accent" }: { readonly children: string; readonly tone?: "accent" | "warning" }) {
  return <Badge tone={tone}>{children}</Badge>;
}

function DigestRow({
  row,
  lead,
}: {
  readonly row: DigestRowView;
  readonly lead: boolean;
}) {
  const content = (
    <>
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={cx(
              "min-w-0 text-text-primary",
              lead ? "text-body-lg" : "text-body",
            )}
          >
            {row.headline}
          </span>
          {row.stale ? <Tag tone="warning">{digestCopy.rows.stale}</Tag> : null}
        </div>
        {row.unavailable ? (
          <span className="text-body text-text-secondary">
            {digestCopy.rows.unavailableBody}
          </span>
        ) : (
          <>
            {row.detail === null ? null : (
              <span className="text-caption text-text-secondary">{row.detail}</span>
            )}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <time
                dateTime={row.timeIso}
                className="font-mono text-caption text-text-secondary"
              >
                {row.timeLabel}
              </time>
              {row.waitLabel === null ? null : (
                <span className="text-caption text-clay-700">{row.waitLabel}</span>
              )}
            </div>
          </>
        )}
      </div>
    </>
  );

  if (row.href === null) {
    return (
      <li className="border-b border-border py-3 last:border-b-0">
        <div className="flex items-start gap-3 opacity-80" aria-disabled="true">
          <div className="min-w-0 flex-1">{content}</div>
        </div>
      </li>
    );
  }

  return (
    <li className="border-b border-border last:border-b-0">
      <Link
        href={row.href}
        aria-label={row.openLabel}
        className={cx(
          "flex items-start gap-3 rounded-sm py-3 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
          focusRing,
        )}
      >
        <div className="min-w-0 flex-1">{content}</div>
        <Icon
          name="chevron-down"
          size="sm"
          className="mt-1 shrink-0 -rotate-90 text-text-secondary"
        />
      </Link>
    </li>
  );
}

function GroupHeading({ group }: { readonly group: DigestGroupView }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <h2 className="text-heading-2 text-text-primary">{group.label}</h2>
      <p className="font-mono text-caption text-text-secondary">
        {digestCopy.group.count(group.count)}
      </p>
    </div>
  );
}

function GroupRows({
  group,
  lead,
}: {
  readonly group: DigestGroupView;
  readonly lead: boolean;
}) {
  return (
    <ul className="flex flex-col border-t border-border">
      {group.rows.map((row) => (
        <DigestRow key={row.id} row={row} lead={lead} />
      ))}
    </ul>
  );
}

/**
 * One category group. A digest of more than 20 items collapses each category to a summary with
 * its count; opening the category reveals its rows in the order the API returned them, so a
 * stale approval still leads once the waiting category opens (Screen 27 → Grouped, Stale).
 */
function DigestGroup({
  group,
  grouped,
  lead,
}: {
  readonly group: DigestGroupView;
  readonly grouped: boolean;
  readonly lead: boolean;
}) {
  if (!grouped) {
    return (
      <section aria-labelledby={`digest-${group.category}`} className="flex flex-col gap-3">
        <div id={`digest-${group.category}`}>
          <GroupHeading group={group} />
        </div>
        <GroupRows group={group} lead={lead} />
      </section>
    );
  }

  return (
    <details className="group flex flex-col gap-3">
      <summary
        className={cx(
          "flex cursor-pointer list-none flex-wrap items-baseline justify-between gap-2 rounded-sm py-1",
          focusRing,
        )}
      >
        <span className="text-heading-2 text-text-primary">{group.label}</span>
        <span className="flex items-center gap-3 font-mono text-caption text-text-secondary">
          {digestCopy.group.count(group.count)}
          <Icon
            name="chevron-down"
            size="sm"
            className="transition-transform duration-150 group-open:rotate-180 motion-reduce:transition-none"
          />
        </span>
      </summary>
      <GroupRows group={group} lead={lead} />
    </details>
  );
}

function EarlierDigests({
  earlier,
  olderSelected,
}: {
  readonly earlier: readonly DigestEarlierView[];
  readonly olderSelected: boolean;
}) {
  if (earlier.length === 0 && !olderSelected) return null;

  return (
    <section className="flex flex-col gap-3">
      <details open={olderSelected} className="group flex flex-col gap-2">
        <summary
          className={cx(
            "flex cursor-pointer list-none flex-wrap items-baseline justify-between gap-2 rounded-sm py-1",
            focusRing,
          )}
        >
          <span className="text-heading-2 text-text-primary">
            {digestCopy.earlier.heading}
          </span>
          <span className="flex items-center gap-3 font-mono text-caption text-text-secondary">
            {digestCopy.earlier.count(earlier.length)}
            <Icon
              name="chevron-down"
              size="sm"
              className="transition-transform duration-150 group-open:rotate-180 motion-reduce:transition-none"
            />
          </span>
        </summary>
        <ul className="flex flex-col border-t border-border">
          {olderSelected ? (
            <li className="border-b border-border">
              <Link
                href="/digest"
                className={cx(
                  "flex flex-wrap items-baseline justify-between gap-2 rounded-sm py-3 text-label text-dusk-700 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
                  focusRing,
                )}
              >
                {digestCopy.earlier.latest}
              </Link>
            </li>
          ) : null}
          {earlier.map((item) => (
            <li key={item.id} className="border-b border-border last:border-b-0">
              <Link
                href={item.href}
                aria-current={item.selected ? "page" : undefined}
                aria-label={digestCopy.earlier.open(item.label)}
                className={cx(
                  "flex flex-wrap items-baseline justify-between gap-2 rounded-sm py-3 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
                  focusRing,
                )}
              >
                <span className="text-label text-text-primary">{item.label}</span>
                <span className="font-mono text-caption text-text-secondary">
                  {item.selected
                    ? digestCopy.earlier.selected
                    : digestCopy.earlier.built(item.builtLabel)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </details>
    </section>
  );
}

function DigestBody({ groups, totalItems }: { readonly groups: readonly DigestGroupView[]; readonly totalItems: number }) {
  const grouped = totalItems > 20;
  return (
    <div className="flex flex-col gap-7">
      {grouped ? (
        <p className="text-caption text-text-secondary">{digestCopy.group.collapseHint}</p>
      ) : null}
      {groups.map((group) =>
        group.category === "pending_approval" ? (
          <Card
            key={group.category}
            tone="secondary"
            className="flex flex-col gap-3 border-dusk-300 p-4 tablet:p-5"
          >
            <DigestGroup group={group} grouped={grouped} lead />
          </Card>
        ) : (
          <DigestGroup
            key={group.category}
            group={group}
            grouped={grouped}
            lead={false}
          />
        ),
      )}
    </div>
  );
}

/**
 * Screen 27, Digest. The approvals still waiting own the first view; the remaining categories,
 * the earlier-digest selector, and the full action log follow. Every declared state composes in
 * place: empty, empty day, held, failed, error, grouped, stale, and unavailable (FEAT-012, Flow 11).
 */
export function DigestView({
  status,
  period,
  built,
  groups,
  totalItems,
  held,
  heldResumeLabel,
  emptyDay,
  earlier,
  olderSelected,
  empty,
  digestHour,
  onRetry,
}: DigestViewProps) {
  return (
    <div className="flex flex-col gap-8">
      <DigestTelemetry
        digestHour={digestHour}
        enabled={status !== "error"}
      />
      <DigestHeader />

      <OfflineNotice
        title={digestCopy.offline.title}
        body={digestCopy.offline.body}
      />

      {status === "error" ? (
        <Alert
          tone="error"
          title={digestCopy.error.title}
          action={<RetryButton label={digestCopy.error.retry} />}
        >
          {digestCopy.error.body}
        </Alert>
      ) : status === "empty" && empty !== null ? (
        <div className="flex flex-col gap-5">
          <EmptyState
            title={empty.enabled ? digestCopy.empty.title : digestCopy.empty.disabledTitle}
            body={
              empty.enabled
                ? empty.nextHourLabel === null
                  ? digestCopy.empty.bodyNoTime
                  : digestCopy.empty.body(empty.nextHourLabel)
                : digestCopy.empty.disabledBody
            }
            headingLevel={2}
            action={
              <ButtonLink variant="outline" href="/settings">
                {digestCopy.empty.action}
              </ButtonLink>
            }
          />
        </div>
      ) : status === "failed" ? (
        <div className="flex flex-col gap-7">
          {period === null || built === null ? null : (
            <PeriodHeading period={period} built={built} />
          )}
          <Alert
            tone="error"
            title={digestCopy.failed.title}
            action={<RetryDigest onRetry={onRetry} />}
          >
            {digestCopy.failed.body}
          </Alert>
          <div>
            <ButtonLink variant="ghost" href="/activity" className="px-0">
              {digestCopy.actionLog}
            </ButtonLink>
          </div>
          <EarlierDigests earlier={earlier} olderSelected={olderSelected} />
        </div>
      ) : (
        <div className="flex flex-col gap-7">
          {period === null || built === null ? null : (
            <PeriodHeading period={period} built={built} />
          )}

          {held ? (
            <Alert tone="warning" title={digestCopy.held.title}>
              {heldResumeLabel === null
                ? digestCopy.held.bodyNoTime
                : digestCopy.held.body(heldResumeLabel)}
            </Alert>
          ) : null}

          {emptyDay ? (
            <div className="flex flex-col gap-2">
              <h2 className="text-heading-2 text-text-primary">
                {digestCopy.emptyDay.title}
              </h2>
              <p className="max-w-2xl text-body text-text-secondary">
                {digestCopy.emptyDay.body}
              </p>
            </div>
          ) : null}

          <DigestBody groups={groups} totalItems={totalItems} />

          <div>
            <ButtonLink variant="ghost" href="/activity" className="px-0">
              {digestCopy.actionLog}
            </ButtonLink>
          </div>

          <EarlierDigests earlier={earlier} olderSelected={olderSelected} />
        </div>
      )}
    </div>
  );
}

import type { Report } from "../../lib/server/admin-api";
import {
  formatAge,
  formatUtc,
  reportCategoryLabel,
  reportSourceLabel,
  reportStatusLabel,
} from "../../lib/format";
import { Badge } from "../ui/badge";
import { ButtonLink } from "../ui/button";
import { EmptyState } from "../ui/empty-state";
import { Icon } from "../ui/icon";
import {
  priorityFor,
  priorityLabel,
  priorityShortLabel,
  priorityTone,
  reportStatusTone,
} from "../signals";
import type { QueueFiltersState } from "./params";
import { hasFilters, queueHref } from "./params";

/** The ledger keeps its column rhythm without wrapping a timestamp or a badge. */
const LEDGER_COLUMNS =
  "desktop:grid-cols-[minmax(0,0.7fr)_minmax(0,1.6fr)_minmax(0,0.9fr)_minmax(0,0.9fr)_minmax(0,1.2fr)_minmax(0,1fr)]";

export interface QueueMetricsData {
  openReports: number;
  safetyHolds: number;
  failedActions: number;
  generatedAt: string;
}

export interface QueueViewProps {
  reports: readonly Report[];
  metrics: QueueMetricsData | null;
  filters: QueueFiltersState;
  nextCursor: string | null;
  now: Date;
  returnHref?: string;
}

function QueueMetrics({ metrics }: Readonly<{ metrics: QueueMetricsData | null }>) {
  if (metrics === null) {
    return (
      <p className="border-y border-border py-3 text-caption text-text-secondary">
        Counts are unavailable right now. The queue below is still current.
      </p>
    );
  }

  const entries = [
    { label: "Open cases", value: metrics.openReports },
    { label: "Safety holds", value: metrics.safetyHolds },
    { label: "Failed actions", value: metrics.failedActions },
  ];

  return (
    <section aria-label="Queue metrics">
      <dl className="grid grid-cols-3 divide-x divide-border border-y border-border">
        {entries.map((entry) => (
          <div key={entry.label} className="px-3 py-4 tablet:px-4">
            <dt className="font-mono text-caption uppercase tracking-wide text-text-secondary">
              {entry.label}
            </dt>
            <dd className="mt-1 font-mono text-heading-1 text-text-primary tablet:text-display-2">
              {entry.value}
            </dd>
          </div>
        ))}
      </dl>
      <p className="mt-2 font-mono text-caption text-text-secondary">
        Counts generated{" "}
        <time dateTime={metrics.generatedAt}>{formatUtc(metrics.generatedAt)}</time>
      </p>
    </section>
  );
}

function CaseMeta({ report, now }: Readonly<{ report: Report; now: Date }>) {
  return (
    <dl className="flex flex-wrap gap-x-5 gap-y-1 text-caption">
      <div className="flex gap-1">
        <dt className="text-text-secondary">Age</dt>
        <dd className="font-mono text-text-primary">{formatAge(report.createdAt, now)}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="text-text-secondary">Opened</dt>
        <dd className="font-mono text-text-primary">{formatUtc(report.createdAt)}</dd>
      </div>
      <div className="flex gap-1">
        <dt className="text-text-secondary">Source</dt>
        <dd className="text-text-primary">{reportSourceLabel(report.source)}</dd>
      </div>
      {report.holdId !== null ? (
        <div className="flex min-w-0 gap-1">
          <dt className="text-text-secondary">Hold</dt>
          <dd className="truncate font-mono text-text-primary" title={report.holdId}>
            {report.holdId}
          </dd>
        </div>
      ) : null}
    </dl>
  );
}

/**
 * Screen 20: the oldest high-priority open case owns the queue as one flat
 * paper panel with a dusk rule; metrics stay a compact strip, filters a hairline
 * tray, and the remaining cases a ledger that keeps its column rhythm on the
 * desktop and folds to a clean row on the tablet.
 */
export function QueueView({
  reports,
  metrics,
  filters,
  nextCursor,
  now,
  returnHref = "/admin",
}: QueueViewProps) {
  const caseHref = (caseId: string): string =>
    `/admin/reports/${caseId}?from=${encodeURIComponent(returnHref)}`;
  const filtered =
    filters.priority === "all"
      ? [...reports]
      : reports.filter((report) => priorityFor(report.category) === filters.priority);
  const open = filtered.filter(
    (report) => report.status === "open" || report.status === "triaged",
  );
  // The focus case is always the oldest high-priority open case, regardless of
  // the row sort the reviewer chose.
  const lead = open.find((report) => priorityFor(report.category) === "high") ?? open[0];
  const ordered = filters.sort === "newest" ? [...filtered].reverse() : filtered;
  const rows = lead === undefined ? ordered : ordered.filter((report) => report.id !== lead.id);
  const filteredView = hasFilters(filters);

  if (ordered.length === 0) {
    return (
      <div className="mt-5 flex flex-col gap-5">
        <QueueMetrics metrics={metrics} />
        {filteredView ? (
          <EmptyState
            title="No cases match these filters"
            description="0 cases match these filters. Try a different status, category, or priority."
            action={
              <ButtonLink variant="outline" href="/admin">
                Clear filters
              </ButtonLink>
            }
          />
        ) : (
          <EmptyState
            title="The queue is clear"
            description={`No open cases right now. Last refreshed ${formatUtc(
              metrics?.generatedAt ?? now.toISOString(),
            )}.`}
            action={
              <ButtonLink variant="outline" href="/admin">
                Refresh queue
              </ButtonLink>
            }
          />
        )}
      </div>
    );
  }

  return (
    <div className="mt-5 flex flex-col gap-6">
      <QueueMetrics metrics={metrics} />

      {lead !== undefined ? (
        <section
          aria-labelledby="lead-case"
          className="border-y border-l-2 border-border border-l-dusk-700 bg-surface-secondary py-5 pl-4 pr-4 dark:border-l-dusk-500 tablet:pl-5"
        >
          <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
            {priorityFor(lead.category) === "high"
              ? "Oldest high-priority case"
              : "Oldest open case"}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <h2
              id="lead-case"
              className="font-display text-display-2 text-text-primary"
            >
              {reportCategoryLabel(lead.category)}
            </h2>
            <Badge tone={priorityTone(priorityFor(lead.category))} dot>
              {priorityLabel(priorityFor(lead.category))}
            </Badge>
            <Badge tone={reportStatusTone(lead.status)} dot>
              {reportStatusLabel(lead.status)}
            </Badge>
          </div>
          <p className="mt-3 max-w-prose text-body-lg text-text-secondary line-clamp-2">
            {lead.detail}
          </p>
          <div className="mt-4">
            <CaseMeta report={lead} now={now} />
          </div>
          <div className="mt-4">
            <ButtonLink href={caseHref(lead.id)}>
              Open case
              <Icon name="arrow-right" size="sm" />
            </ButtonLink>
          </div>
        </section>
      ) : null}

      {rows.length > 0 ? (
        <section aria-labelledby="queue-rows">
          <h2
            id="queue-rows"
            className="font-mono text-caption uppercase tracking-wide text-text-secondary"
          >
            {lead === undefined ? "Cases" : "More cases"}
          </h2>
          <div
            className={
              "mt-2 hidden border-b border-border py-2 font-mono text-caption uppercase tracking-wide text-text-secondary desktop:grid desktop:gap-3 " +
              LEDGER_COLUMNS
            }
          >
            <span>Age</span>
            <span>Category</span>
            <span>Priority</span>
            <span>Status</span>
            <span>Hold</span>
            <span className="text-right">Open</span>
          </div>
          <ul>
            {rows.map((report) => {
              const priority = priorityFor(report.category);
              return (
                <li key={report.id}>
                  <a
                    href={caseHref(report.id)}
                    className={
                      "flex flex-wrap items-baseline gap-x-3 gap-y-2 border-b border-border py-3 hover:bg-surface-secondary desktop:grid desktop:items-center desktop:gap-3 " +
                      LEDGER_COLUMNS
                    }
                  >
                    <span className="font-mono text-caption text-text-secondary">
                      {formatAge(report.createdAt, now)}
                    </span>
                    <span className="text-body text-text-primary">
                      {reportCategoryLabel(report.category)}
                    </span>
                    <span>
                      <Badge tone={priorityTone(priority)} dot>
                        {priorityShortLabel(priority)}
                      </Badge>
                    </span>
                    <span>
                      <Badge tone={reportStatusTone(report.status)} dot>
                        {reportStatusLabel(report.status)}
                      </Badge>
                    </span>
                    <span className="min-w-0 font-mono text-caption text-text-secondary">
                      {report.holdId !== null ? (
                        <span className="block truncate" title={report.holdId}>
                          <span className="text-text-secondary">Hold </span>
                          <span className="text-text-primary">{report.holdId}</span>
                        </span>
                      ) : (
                        <span aria-label="No hold">—</span>
                      )}
                    </span>
                    <span className="flex items-center gap-1 whitespace-nowrap text-label text-dusk-500 desktop:justify-end">
                      Open case
                      <Icon name="arrow-right" size="sm" />
                    </span>
                  </a>
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      {nextCursor !== null ? (
        <div>
          <ButtonLink variant="outline" href={queueHref(filters, nextCursor)}>
            Load more cases
          </ButtonLink>
        </div>
      ) : null}
    </div>
  );
}

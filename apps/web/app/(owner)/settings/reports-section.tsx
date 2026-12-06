"use client";

/**
 * Screen 18 → Reports section (FEAT-010).
 *
 * Lists the reports the viewer filed and the outcome each case reached, with a link back to the
 * thread. The section keeps its last loaded rows while offline; a failed read retries in place
 * without taking the profile or notification controls away.
 */
import Link from "next/link";
import { useId } from "react";

import { Alert, Badge } from "@/components/primitives";

import { RetryButton } from "../home/notices";
import { settingsCopy } from "./copy";
import {
  formatDateTime,
  reportCategoryLabel,
  reportOutcome,
  reportStatusLabel,
  reportStatusTone,
  type Report,
} from "./format";
import { useOnline } from "./use-online";

export interface ReportsSectionProps {
  readonly reports: readonly Report[];
  /** Display name per thread, so a row names the conversation instead of its identifier. */
  readonly threadNames: Readonly<Record<string, string>>;
  readonly locale: string;
  readonly timeZone: string;
  readonly loadFailed?: boolean;
}

export function ReportsSection({
  reports,
  threadNames,
  locale,
  timeZone,
  loadFailed = false,
}: ReportsSectionProps) {
  const online = useOnline();
  const headingId = useId();

  return (
    <section
      id="reports"
      aria-labelledby={headingId}
      className="flex flex-col gap-4 border-t border-border pt-6"
    >
      <div className="flex flex-col gap-1">
        <h2 id={headingId} className="font-display text-heading-2 text-text-primary">
          {settingsCopy.reports.heading}
        </h2>
        <p className="text-body text-text-secondary">{settingsCopy.reports.intro}</p>
      </div>

      {online ? null : (
        <Alert tone="warning" title={settingsCopy.reports.offline.title}>
          {settingsCopy.reports.offline.body}
        </Alert>
      )}

      {loadFailed ? (
        <Alert
          tone="error"
          title={settingsCopy.reports.errorTitle}
          action={<RetryButton label={settingsCopy.reports.retry} />}
        >
          {settingsCopy.reports.errorBody}
        </Alert>
      ) : reports.length === 0 ? (
        <p className="text-body text-text-secondary">{settingsCopy.reports.empty}</p>
      ) : (
        <ul className="flex flex-col border-t border-border">
          {reports.map((report) => {
            const threadId = report.threadId;
            const threadName =
              threadId === undefined
                ? settingsCopy.reports.threadFallback
                : (threadNames[threadId] ?? settingsCopy.reports.threadFallback);
            const resolvedAt =
              report.resolvedAt === undefined
                ? null
                : formatDateTime(report.resolvedAt, locale, timeZone);
            return (
              <li
                key={report.id}
                className="flex flex-col gap-2 border-b border-border py-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Link
                    href={threadId === undefined ? "/threads" : `/threads/${threadId}`}
                    className="text-label text-text-primary underline-offset-2 hover:underline"
                  >
                    {threadName}
                  </Link>
                  <Badge tone={reportStatusTone(report.status)}>
                    {reportStatusLabel(report.status)}
                  </Badge>
                </div>

                <p className="text-body text-text-secondary">
                  {reportOutcome(report.status)}
                </p>

                <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-caption">
                  <dt className="text-text-secondary">
                    {settingsCopy.reports.categoryLabel}
                  </dt>
                  <dd className="text-text-primary">
                    {reportCategoryLabel(report.category)}
                  </dd>
                  <dt className="text-text-secondary">
                    {settingsCopy.reports.filedLabel}
                  </dt>
                  <dd className="text-text-primary">
                    {formatDateTime(report.createdAt, locale, timeZone)}
                  </dd>
                  {resolvedAt === null ? null : (
                    <>
                      <dt className="text-text-secondary">
                        {settingsCopy.reports.resolvedLabel}
                      </dt>
                      <dd className="text-text-primary">{resolvedAt}</dd>
                    </>
                  )}
                </dl>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}

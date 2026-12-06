import Link from "next/link";

import { Alert } from "../../../../components/primitives";

import { RetryButton } from "../../home/notices";
import { threadCopy } from "./thread-copy";
import {
  formatDateTime,
  reportCategoryLabel,
  reportStatusText,
} from "./thread-format";
import type { Report } from "./thread-types";

export interface ThreadReportNoticeProps {
  /** The viewer's latest report on this thread, or null when none was filed. */
  readonly report: Report | null;
  readonly locale: string;
  readonly timeZone: string;
  /** The reports read failed; the notice retries without taking the conversation away. */
  readonly failed?: boolean;
}

/**
 * Screen 8 → Report status notice (FEAT-010). It shows the latest report this viewer filed on this
 * thread, with the category, the filed time, the case outcome, and a path to the reports section in
 * Settings. A closed case adds its resolution date; no state exposes review detail or the other
 * party's personal data.
 */
export function ThreadReportNotice({
  report,
  locale,
  timeZone,
  failed = false,
}: ThreadReportNoticeProps) {
  if (failed) {
    return (
      <Alert
        tone="error"
        title={threadCopy.reportStatus.errorTitle}
        action={<RetryButton label={threadCopy.reportStatus.retry} />}
      >
        {threadCopy.reportStatus.errorBody}
      </Alert>
    );
  }

  if (report === null) return null;

  const status = reportStatusText(report.status);
  const resolvedAt =
    status.closed && report.resolvedAt !== undefined
      ? formatDateTime(report.resolvedAt, locale, timeZone)
      : null;

  return (
    <Alert tone="info" title={status.title}>
      <div className="flex flex-col gap-3">
        <p>{status.outcome}</p>

        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-caption">
          <dt className="text-text-secondary">{threadCopy.reportStatus.category}</dt>
          <dd className="text-text-primary">{reportCategoryLabel(report.category)}</dd>
          <dt className="text-text-secondary">{threadCopy.reportStatus.filed}</dt>
          <dd className="text-text-primary">
            {formatDateTime(report.createdAt, locale, timeZone)}
          </dd>
          {resolvedAt === null ? null : (
            <>
              <dt className="text-text-secondary">{threadCopy.reportStatus.resolvedOn}</dt>
              <dd className="text-text-primary">{resolvedAt}</dd>
            </>
          )}
        </dl>

        <Link
          href="/settings#reports"
          className="w-fit text-label text-dusk-500 underline-offset-2 hover:underline"
        >
          {threadCopy.reportStatus.settingsLink}
        </Link>
      </div>
    </Alert>
  );
}

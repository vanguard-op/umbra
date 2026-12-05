import { formatAge, formatUtc, reportCategoryLabel, reportSourceLabel, reportStatusLabel } from "../../lib/format";
import type { Report } from "../../lib/server/admin-api";

import { Badge } from "../ui";

export interface CaseSummaryProps {
  report: Report;
  reporterAccountDeleted: boolean;
  /** Request time, so case age is server-computed rather than read from a client clock. */
  now: Date;
}

function statusTone(status: Report["status"]): "accent" | "success" | "neutral" {
  if (status === "open") return "accent";
  if (status === "triaged") return "neutral";
  return "success";
}

/**
 * Case summary (Screen 21): report class, detail, age, source, and the reporter
 * reference. A deleted reporter shows the pseudonymous reference and a notice,
 * never a name, email, or photo (NFR-036).
 */
export function CaseSummary({ report, reporterAccountDeleted, now }: CaseSummaryProps) {
  return (
    <section aria-labelledby="case-summary-heading" className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="case-summary-heading" className="font-display text-heading-2">
          {reportCategoryLabel(report.category)}
        </h2>
        <Badge tone={statusTone(report.status)}>{reportStatusLabel(report.status)}</Badge>
        <span className="font-mono text-caption text-text-secondary">
          {formatAge(report.createdAt, now)} old
        </span>
      </div>

      <p className="max-w-prose font-body text-body-lg text-text-primary">
        {report.detail.length > 0 ? report.detail : "No description was provided with this case."}
      </p>

      <dl className="grid gap-x-6 gap-y-1 font-body text-caption text-text-secondary tablet:grid-cols-2">
        <div className="flex flex-wrap gap-2">
          <dt>Source</dt>
          <dd className="text-text-primary">{reportSourceLabel(report.source)}</dd>
        </div>
        <div className="flex flex-wrap gap-2">
          <dt>Reporter reference</dt>
          <dd className="font-mono text-text-primary">
            {report.reporterRef ?? "No reporter reference"}
          </dd>
        </div>
        <div className="flex flex-wrap gap-2">
          <dt>Opened</dt>
          <dd className="text-text-primary">{formatUtc(report.createdAt)}</dd>
        </div>
        <div className="flex flex-wrap gap-2">
          <dt>Case</dt>
          <dd className="font-mono text-text-primary">{report.id}</dd>
        </div>
      </dl>

      {reporterAccountDeleted ? (
        <p className="rounded-md border border-border bg-ink-200 px-3 py-2 font-body text-caption text-text-secondary">
          The reporter&apos;s account was deleted. The pseudonymous reference above is kept so the
          case stays traceable without identity.
        </p>
      ) : null}
    </section>
  );
}

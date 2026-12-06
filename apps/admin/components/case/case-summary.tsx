import type { AdminCaseDetail } from "../../lib/server/admin-api";
import {
  formatAge,
  formatUtc,
  reportCategoryLabel,
  reportSourceLabel,
  reportStatusLabel,
} from "../../lib/format";
import {
  priorityFor,
  priorityLabel,
  priorityTone,
  reportStatusTone,
} from "../signals";
import { Alert } from "../ui/alert";
import { Badge } from "../ui/badge";
import { Section } from "../ui/card";

export interface CaseSummaryProps {
  detail: AdminCaseDetail;
  now: Date;
}

/** Report class, detail, age, source, and the reporter reference (Screen 21). */
export function CaseSummary({ detail, now }: CaseSummaryProps) {
  const { report } = detail;
  const priority = priorityFor(report.category);

  return (
    <Section title="Case summary">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={priorityTone(priority)} dot>
          {priorityLabel(priority)}
        </Badge>
        <Badge tone={reportStatusTone(report.status)} dot>
          {reportStatusLabel(report.status)}
        </Badge>
        <Badge tone="neutral">{reportCategoryLabel(report.category)}</Badge>
      </div>

      <p className="mt-3 max-w-prose whitespace-pre-wrap text-body text-text-primary">
        {report.detail}
      </p>

      <dl className="mt-4 grid grid-cols-2 gap-3 text-caption">
        <div>
          <dt className="text-text-secondary">Source</dt>
          <dd className="text-text-primary">{reportSourceLabel(report.source)}</dd>
        </div>
        <div>
          <dt className="text-text-secondary">Age</dt>
          <dd className="font-mono text-text-primary">
            {formatAge(report.createdAt, now)}
          </dd>
        </div>
        <div>
          <dt className="text-text-secondary">Opened</dt>
          <dd className="font-mono text-text-primary">{formatUtc(report.createdAt)}</dd>
        </div>
        <div>
          <dt className="text-text-secondary">Reporter reference</dt>
          <dd className="font-mono text-text-primary">
            {report.reporterRef ?? "Not provided"}
          </dd>
        </div>
      </dl>

      {detail.reporterAccountDeleted ? (
        <Alert tone="info" className="mt-4" title="Reporter account deleted">
          The reporter&rsquo;s account was deleted. Only the pseudonymous reference is kept;
          no name, email, or photo is available.
        </Alert>
      ) : null}
    </Section>
  );
}

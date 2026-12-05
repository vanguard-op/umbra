import { formatUtc, reportStatusLabel } from "../../lib/format";
import type { Report } from "../../lib/server/admin-api";

import { ResolutionActions } from "./resolution-actions";

export interface EnforcementPanelProps {
  report: Report;
  caseId: string;
  canResolve: boolean;
}

const DECIDED: ReadonlySet<Report["status"]> = new Set(["resolved", "dismissed"]);

/**
 * Resolution panel (Screen 21; FEAT-014).
 *
 * A decided case reads as read-only with its resolution time. An open case
 * offers Resolve and Dismiss only to a role that may enforce; Support keeps the
 * read-only view and the staff banner states the boundary once.
 */
export function EnforcementPanel({ report, caseId, canResolve }: EnforcementPanelProps) {
  const decided = DECIDED.has(report.status);

  return (
    <section aria-labelledby="resolution-heading" className="flex flex-col gap-3">
      <h2 id="resolution-heading" className="font-display text-heading-2">
        Resolution
      </h2>

      {decided ? (
        <div className="flex flex-col gap-1">
          <p className="font-body text-label font-medium text-text-primary">
            {reportStatusLabel(report.status)}
          </p>
          <p className="font-body text-caption text-text-secondary">
            {report.resolvedAt === null
              ? "Resolution time is unavailable."
              : `Closed ${formatUtc(report.resolvedAt)}`}
          </p>
          <p className="font-body text-caption text-text-secondary">
            This case is read-only.
          </p>
        </div>
      ) : canResolve ? (
        <div className="flex flex-col gap-3">
          <p className="font-body text-body text-text-secondary">
            Close the case after the reviewing action is complete, or dismiss it when no action is
            needed.
          </p>
          <ResolutionActions caseId={caseId} />
        </div>
      ) : (
        <p className="font-body text-body text-text-secondary">
          Your role can read this case but cannot resolve it.
        </p>
      )}
    </section>
  );
}

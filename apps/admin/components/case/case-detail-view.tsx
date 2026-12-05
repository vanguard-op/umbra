import { CaseSummary } from "./case-summary";
import { AccountPanel } from "./account-panel";
import { EnforcementPanel } from "./enforcement-panel";
import { HoldPanel } from "./hold-panel";
import { ThreadTranscript } from "./thread-transcript";
import { can } from "../../lib/server/authorize";
import type { StaffRole } from "../../lib/server/session";
import type { AdminCaseDetail } from "../../lib/server/admin-api";
import { Card, InlineLink } from "../ui";

export interface CaseDetailViewProps {
  detail: AdminCaseDetail;
  caseId: string;
  role: StaffRole;
  now: Date;
}

/**
 * Case Detail composition (Screen 21).
 *
 * The transcript leads the first view so the reported or held message and its
 * disclosure label own the screen; the hold, account, and resolution panels sit
 * in a quieter context rail. Support receives the same read view without any
 * enforcement control.
 */
export function CaseDetailView({ detail, caseId, role, now }: CaseDetailViewProps) {
  const canDecideHold = can(role, "decide_hold");
  const canResolve = can(role, "resolve_case");
  const holdMessageId = detail.hold?.messageId ?? null;

  return (
    <div className="flex flex-col gap-6">
      <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-2">
        <InlineLink href="/admin">Cases</InlineLink>
        <span aria-hidden="true" className="font-body text-caption text-text-secondary">
          /
        </span>
        <span className="font-mono text-caption text-text-secondary">{detail.report.id}</span>
      </nav>

      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <h1 className="font-display text-heading-1 text-text-primary">Case detail</h1>
        <span className="font-mono text-caption text-text-secondary">{caseId}</span>
      </div>

      <Card>
        <CaseSummary
          report={detail.report}
          reporterAccountDeleted={detail.reporterAccountDeleted}
          now={now}
        />
      </Card>

      <div className="grid gap-6 desktop:grid-cols-3 desktop:items-start">
        <div className="desktop:col-span-2">
          <ThreadTranscript
            messages={detail.messages}
            report={detail.report}
            holdMessageId={holdMessageId}
          />
        </div>

        <aside className="flex flex-col gap-4">
          <Card>
            <HoldPanel hold={detail.hold} caseId={caseId} canDecide={canDecideHold} />
          </Card>
          <Card>
            <AccountPanel owner={detail.owner} shadow={detail.shadow} />
          </Card>
          <Card>
            <EnforcementPanel report={detail.report} caseId={caseId} canResolve={canResolve} />
          </Card>
        </aside>
      </div>
    </div>
  );
}

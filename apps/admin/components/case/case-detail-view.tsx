import type { AdminCaseDetail } from "../../lib/server/admin-api";
import type {
  DecideHoldAction,
  ResolveCaseAction,
  SuspendAccountAction,
  SuspendShadowAction,
  WarnAccountAction,
} from "./actions";
import { AccountActions } from "./account-actions";
import { AccountPanel } from "./account-panel";
import { ActionHistory } from "./action-history";
import { CaseSummary } from "./case-summary";
import { EnforcementPanel } from "./enforcement-panel";
import { HoldPanel } from "./hold-panel";
import { MessageFocus } from "./message-focus";
import { ThreadTranscript } from "./thread-transcript";

export interface CaseDetailViewProps {
  detail: AdminCaseDetail;
  now: Date;
  canResolve: boolean;
  canDecideHold: boolean;
  canEnforce?: boolean;
  resolveAction: ResolveCaseAction;
  decideHoldAction: DecideHoldAction;
  suspendShadowAction: SuspendShadowAction;
  suspendAccountAction: SuspendAccountAction;
  warnAccountAction: WarnAccountAction;
  backHref?: string;
}

/**
 * Screen 21: the message and its disclosure label lead; the summary, hold,
 * accounts, transcript, and decision panels follow as supporting context.
 */
export function CaseDetailView({
  detail,
  now,
  canResolve,
  canDecideHold,
  canEnforce = canResolve,
  resolveAction,
  decideHoldAction,
  suspendShadowAction,
  suspendAccountAction,
  warnAccountAction,
  backHref = "/admin",
}: CaseDetailViewProps) {
  const { report } = detail;
  const caseOpen = report.status === "open" || report.status === "triaged";

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-6 tablet:px-6 desktop:px-8">
      <nav
        aria-label="Breadcrumb"
        className="flex min-w-0 flex-wrap items-center gap-2 text-caption"
      >
        <a href={backHref} className="text-dusk-500 hover:underline">
          Cases
        </a>
        <span aria-hidden="true" className="text-text-secondary">
          /
        </span>
        <span className="break-all font-mono text-text-secondary">{report.id}</span>
      </nav>

      <div className="mt-5">
        <MessageFocus detail={detail} />
      </div>

      <div className="mt-6 grid gap-6 desktop:grid-cols-[minmax(0,1.65fr)_minmax(var(--umbra-admin-aside),0.9fr)] desktop:gap-8">
        <div className="flex min-w-0 flex-col gap-6">
          <CaseSummary detail={detail} now={now} />
          <ThreadTranscript detail={detail} />
          <ActionHistory actions={detail.actions} />
        </div>

        <aside className="flex min-w-0 flex-col gap-6">
          <AccountPanel detail={detail} />
          <AccountActions
            caseId={report.id}
            owner={detail.owner}
            shadow={detail.shadow}
            caseOpen={caseOpen}
            canEnforce={canEnforce}
            suspendShadowAction={suspendShadowAction}
            suspendAccountAction={suspendAccountAction}
            warnAccountAction={warnAccountAction}
          />
          <HoldPanel
            detail={detail}
            caseId={report.id}
            caseOpen={caseOpen}
            canDecideHold={canDecideHold}
            action={decideHoldAction}
          />
          <EnforcementPanel
            caseId={report.id}
            status={report.status}
            resolvedAt={report.resolvedAt}
            canResolve={canResolve}
            action={resolveAction}
          />
        </aside>
      </div>
    </div>
  );
}

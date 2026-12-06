import type { ReactNode } from "react";

import {
  Alert,
  Badge,
  ButtonLink,
  Card,
} from "../../../../components/primitives";

import { ActivityHeader } from "../activity-header";
import { actionDetailCopy } from "../copy";
import {
  approvalStatusLabel,
  approvalStatusTone,
  categoryLabel,
  formatActionCost,
  formatActionDateTime,
  riskLabel,
  riskTone,
  serviceLabel,
  sortApprovals,
  statusLabel,
  statusTone,
  type ActionRecord,
  type Approval,
} from "../format";
import { UndoControl } from "./undo-control";
import type { UndoActionInput, UndoActionResult } from "./actions";

export interface ActionDetailViewProps {
  readonly action: ActionRecord;
  readonly approvals: readonly Approval[];
  readonly approvalsError: boolean;
  readonly locale: string;
  readonly timeZone: string;
  readonly onUndo: (input: UndoActionInput) => Promise<UndoActionResult>;
}

function SummaryRow({
  label,
  children,
}: {
  readonly label: string;
  readonly children: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-caption text-text-secondary">{label}</dt>
      <dd className="text-body text-text-primary">{children}</dd>
    </div>
  );
}

function ApprovalHistory({
  approvals,
  locale,
  timeZone,
}: {
  readonly approvals: readonly Approval[];
  readonly locale: string;
  readonly timeZone: string;
}) {
  return (
    <ol className="flex flex-col gap-4">
      {approvals.map((approval) => {
        const decided = approval.decidedAt;
        const timeIso = decided ?? approval.createdAt;
        const timeLabel = formatActionDateTime(timeIso, locale, timeZone);
        return (
          <li
            key={approval.id}
            className="flex flex-col gap-2 border-t border-border pt-4 first:border-t-0 first:pt-0"
          >
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={approvalStatusTone(approval.status)}>
                {approvalStatusLabel(approval.status)}
              </Badge>
              <span className="text-caption text-text-secondary">
                {decided === undefined
                  ? actionDetailCopy.policy.requestedLabel
                  : actionDetailCopy.policy.decidedLabel}
              </span>
              <time
                dateTime={timeIso}
                className="font-mono text-caption text-text-secondary"
              >
                {timeLabel}
              </time>
            </div>

            {approval.note === undefined || approval.note.length === 0 ? null : (
              <p className="text-body text-text-primary">
                <span className="text-text-secondary">
                  {actionDetailCopy.policy.noteLabel}:{" "}
                </span>
                {approval.note}
              </p>
            )}

            {approval.status === "pending" ? (
              <p className="font-mono text-caption text-text-secondary">
                {actionDetailCopy.policy.expiresLabel}{" "}
                {formatActionDateTime(approval.expiresAt, locale, timeZone)}
              </p>
            ) : null}
          </li>
        );
      })}
    </ol>
  );
}

/**
 * Screen 16, Action Detail. The result and the undo control own the screen; the policy decision
 * and its history read as supporting context beneath them (Screen 16 → Visual Focus).
 */
export function ActionDetailView({
  action,
  approvals,
  approvalsError,
  locale,
  timeZone,
  onUndo,
}: ActionDetailViewProps) {
  const ordered = sortApprovals(approvals);
  const createdLabel = formatActionDateTime(action.createdAt, locale, timeZone);
  const executedLabel =
    action.executedAt === undefined
      ? actionDetailCopy.summary.notExecuted
      : formatActionDateTime(action.executedAt, locale, timeZone);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8">
      <ActivityHeader
        backHref="/activity"
        backLabel={actionDetailCopy.back}
        title={actionDetailCopy.title}
      />

      <Card className="flex flex-col gap-5 border-dusk-300 p-5 tablet:p-6 desktop:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={statusTone(action.status)} className="text-label">
              {statusLabel(action.status)}
            </Badge>
            <Badge tone={riskTone(action.riskLevel)}>{riskLabel(action.riskLevel)}</Badge>
          </div>
          <time
            dateTime={action.executedAt ?? action.createdAt}
            className="font-mono text-caption text-text-secondary"
          >
            {action.executedAt === undefined ? createdLabel : executedLabel}
          </time>
        </div>

        <h2 className="max-w-3xl font-display text-display-2 text-text-primary">
          {action.description}
        </h2>

        <dl className="grid grid-cols-1 gap-4 phablet:grid-cols-2 desktop:grid-cols-3">
          <SummaryRow label={actionDetailCopy.summary.category}>
            {categoryLabel(action.category)}
          </SummaryRow>
          <SummaryRow label={actionDetailCopy.summary.service}>
            {serviceLabel(action.targetService)}
          </SummaryRow>
          <SummaryRow label={actionDetailCopy.summary.cost}>
            <span className="font-mono">
              {formatActionCost(action.costCents, locale)}
            </span>
          </SummaryRow>
          <SummaryRow label={actionDetailCopy.summary.created}>
            {createdLabel}
          </SummaryRow>
          <SummaryRow label={actionDetailCopy.summary.executed}>
            {action.executedAt === undefined
              ? actionDetailCopy.summary.notExecuted
              : executedLabel}
          </SummaryRow>
          <SummaryRow label={actionDetailCopy.summary.reference}>
            <span className="break-all font-mono text-caption">
              {action.externalReference ?? actionDetailCopy.summary.referenceNone}
            </span>
          </SummaryRow>
        </dl>

        <div>
          <ButtonLink variant="outline" href={`/threads/${action.threadId}`}>
            {actionDetailCopy.thread.open}
          </ButtonLink>
        </div>
      </Card>

      <UndoControl
        actionId={action.id}
        category={action.category}
        status={action.status}
        reversible={action.reversible}
        onUndo={onUndo}
      />

      <Card as="section" tone="secondary" className="flex flex-col gap-4">
        <h2 id="action-policy-heading" className="font-display text-heading-2 text-text-primary">
          {actionDetailCopy.policy.heading}
        </h2>

        {approvalsError ? (
          <Alert tone="error" title={actionDetailCopy.policy.error}>
            {actionDetailCopy.errors.body}
          </Alert>
        ) : ordered.length === 0 ? (
          <div className="flex flex-col gap-1">
            <p className="text-body text-text-primary">
              {actionDetailCopy.policy.allowedTitle}
            </p>
            <p className="text-body text-text-secondary">
              {actionDetailCopy.policy.allowedBody}
            </p>
          </div>
        ) : (
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-1">
              <p className="text-body text-text-primary">
                {actionDetailCopy.policy.requiredTitle}
              </p>
              <p className="text-body text-text-secondary">
                {actionDetailCopy.policy.requiredBody}
              </p>
            </div>

            <h3 className="text-label text-text-secondary">
              {actionDetailCopy.policy.historyHeading}
            </h3>
            <ApprovalHistory
              approvals={ordered}
              locale={locale}
              timeZone={timeZone}
            />
          </div>
        )}
      </Card>
    </div>
  );
}

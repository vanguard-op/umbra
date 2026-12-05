/**
 * Approval bottom sheet for Screen 8 (FEAT-007; C-001 listApprovals and decideApproval).
 *
 * The sheet shows the proposed action, its risk, cost, and expiry, and asks for an approve or deny
 * decision. A request past `expiresAt` is shown as expired and cannot be decided. The Action Detail
 * and Action Log exits stay disabled until FEAT-008 declares their routes.
 */
import { Alert, Badge, Button } from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";
import {
  actionCategoryLabel,
  failureMessage,
  formatCost,
  formatDateTime,
  riskLabel,
  riskTone,
} from "./thread-format";
import type { ApprovalListItem, SafeFailure } from "./thread-types";

export interface ApprovalSheetProps {
  approval: ApprovalListItem;
  locale: string;
  timeZone: string;
  nowMs: number;
  expired: boolean;
  deciding: boolean;
  decision: "approved" | "denied" | null;
  error: SafeFailure | null;
  onDecide: (status: "approved" | "denied") => void;
  onRequestFresh: () => void;
}

export function ApprovalSheet({
  approval,
  locale,
  timeZone,
  nowMs,
  expired,
  deciding,
  decision,
  error,
  onDecide,
  onRequestFresh,
}: ApprovalSheetProps) {
  const { action } = approval;
  const isExpired = expired || Date.parse(approval.approval.expiresAt) <= nowMs;

  return (
    <section
      aria-label={threadCopy.approval.regionLabel}
      className="rounded-lg border border-border bg-surface-secondary p-4 text-text-primary shadow-2"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="font-body text-caption text-text-secondary">
            {actionCategoryLabel(action.category)}
          </p>
          <h2 className="mt-1 font-display text-heading-2">{threadCopy.approval.title}</h2>
          <p className="mt-1 max-w-prose font-body text-body text-text-secondary">
            {threadCopy.approval.body}
          </p>
        </div>
        <Badge tone={riskTone(action.riskLevel)}>{riskLabel(action.riskLevel)}</Badge>
      </div>

      <p className="mt-4 border-l-2 border-dusk-300 pl-3 font-body text-body-lg text-text-primary">
        {action.description}
      </p>

      <dl className="mt-3 grid gap-3 tablet:grid-cols-3">
        <div>
          <dt className="font-body text-caption text-text-secondary">
            {threadCopy.approval.cost}
          </dt>
          <dd className="mt-1 font-body text-label font-medium">
            {formatCost(action.costCents, locale)}
          </dd>
        </div>
        <div>
          <dt className="font-body text-caption text-text-secondary">
            {threadCopy.approval.expires}
          </dt>
          <dd className="mt-1 font-body text-label font-medium">
            <time dateTime={approval.approval.expiresAt}>
              {formatDateTime(approval.approval.expiresAt, locale, timeZone)}
            </time>
          </dd>
        </div>
        <div>
          <dt className="font-body text-caption text-text-secondary">
            {threadCopy.approval.risk}
          </dt>
          <dd className="mt-1 font-body text-label font-medium">
            {riskLabel(action.riskLevel)}
          </dd>
        </div>
      </dl>

      {error === null ? null : (
        <div className="mt-4">
          <Alert tone="danger" title={threadCopy.actions.generic}>
            <p>{failureMessage(error)}</p>
          </Alert>
        </div>
      )}

      <div className="mt-4" aria-live="polite">
        {decision === "approved" ? (
          <Alert tone="success" title={threadCopy.approval.approved} />
        ) : null}
        {decision === "denied" ? (
          <Alert tone="warning" title={threadCopy.approval.denied} />
        ) : null}

        {decision === null && !isExpired ? (
          <div className="flex flex-wrap gap-2">
            <Button
              loading={deciding}
              disabled={deciding}
              onClick={() => onDecide("approved")}
            >
              {threadCopy.approval.approve}
            </Button>
            <Button
              variant="outline"
              disabled={deciding}
              onClick={() => onDecide("denied")}
            >
              {threadCopy.approval.deny}
            </Button>
          </div>
        ) : null}

        {decision === null && isExpired ? (
          <div>
            <Alert tone="warning" title={threadCopy.approval.expiredTitle}>
              <p>{threadCopy.approval.expiredBody}</p>
            </Alert>
            <div className="mt-3">
              <Button variant="secondary" onClick={onRequestFresh}>
                {threadCopy.approval.requestFresh}
              </Button>
            </div>
          </div>
        ) : null}
      </div>

      <div className="mt-3 flex flex-wrap gap-2 border-t border-border pt-3">
        <Button variant="ghost" disabled title={threadCopy.approval.unavailableUntilLog}>
          {threadCopy.approval.viewDetail}
        </Button>
        <Button variant="ghost" disabled title={threadCopy.approval.unavailableUntilLog}>
          {threadCopy.approval.viewLog}
        </Button>
      </div>
    </section>
  );
}

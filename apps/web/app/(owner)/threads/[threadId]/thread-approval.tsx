/**
 * Approval sheet for Screen 8 (FEAT-007; C-001 listApprovals and decideApproval).
 *
 * The sheet shows the proposed action, its risk, cost, and expiry, and asks for one of the three
 * decisions the screen declares: approve, edit, or deny. Editing uses the revision-5 decision
 * envelope (`edits`) and the response's `previousAction` so the owner sees both versions after an
 * edited approval commits. A request past `expiresAt` is shown as expired and cannot be decided.
 * The Action Detail and Action Log exits stay disabled until FEAT-008 declares their routes.
 */
import { useEffect, useState } from "react";

import { Alert, Badge, Button, TextAreaField, TextField } from "../../../../components/primitives";

import { threadCopy } from "./thread-copy";
import {
  actionCategoryLabel,
  failureMessage,
  formatCost,
  formatDateTime,
  riskLabel,
  riskTone,
} from "./thread-format";
import type {
  ApprovalActionEdits,
  ApprovalDecision,
  ApprovalListItem,
  SafeFailure,
} from "./thread-types";

export interface ApprovalSheetProps {
  approval: ApprovalListItem;
  locale: string;
  timeZone: string;
  nowMs: number;
  expired: boolean;
  deciding: boolean;
  decision: "approved" | "denied" | null;
  outcome: ApprovalDecision | null;
  error: SafeFailure | null;
  onDecide: (status: "approved" | "denied", edits?: ApprovalActionEdits) => void;
  onRequestFresh: () => void;
}

function amountInputValue(costCents: number): string {
  return (costCents / 100).toFixed(2);
}

export function ApprovalSheet({
  approval,
  locale,
  timeZone,
  nowMs,
  expired,
  deciding,
  decision,
  outcome,
  error,
  onDecide,
  onRequestFresh,
}: ApprovalSheetProps) {
  const { action } = approval;
  const isExpired = expired || Date.parse(approval.approval.expiresAt) <= nowMs;

  const [editing, setEditing] = useState(false);
  const [plan, setPlan] = useState(action.description);
  const [amount, setAmount] = useState(amountInputValue(action.costCents));
  const [editError, setEditError] = useState<string | null>(null);

  // A different action is a fresh edit surface; a previous draft must not leak into it.
  useEffect(() => {
    setEditing(false);
    setPlan(action.description);
    setAmount(amountInputValue(action.costCents));
    setEditError(null);
  }, [action.id, action.description, action.costCents]);

  function submitEdit(): void {
    const description = plan.trim();
    if (description.length === 0) {
      setEditError(threadCopy.approval.editPlanEmpty);
      return;
    }
    if (description.length > 500) {
      setEditError(threadCopy.approval.editPlanTooLong);
      return;
    }

    const amountValue = Number(amount.trim());
    if (amount.trim().length === 0 || !Number.isFinite(amountValue) || amountValue < 0) {
      setEditError(threadCopy.approval.editAmountInvalid);
      return;
    }
    const costCents = Math.round(amountValue * 100);

    const edits: ApprovalActionEdits = {};
    if (description !== action.description) edits.description = description;
    if (costCents !== action.costCents) edits.costCents = costCents;
    if (edits.description === undefined && edits.costCents === undefined) {
      setEditError(threadCopy.approval.editNoChange);
      return;
    }

    setEditError(null);
    onDecide("approved", edits);
  }

  const previous = outcome?.previousAction;
  const decidedAction = outcome?.action ?? null;
  const planChanged =
    previous !== undefined &&
    decidedAction !== null &&
    decidedAction.description !== previous.description;
  const amountChanged =
    previous !== undefined && decidedAction !== null && decidedAction.costCents !== previous.costCents;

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
          previous === undefined || decidedAction === null ? (
            <Alert tone="success" title={threadCopy.approval.approved} />
          ) : (
            <Alert tone="success" title={threadCopy.approval.edited}>
              <dl className="grid gap-3 tablet:grid-cols-2">
                {planChanged ? (
                  <div>
                    <dt className="font-body text-caption text-text-secondary">
                      {threadCopy.approval.updatedPlan}
                    </dt>
                    <dd className="mt-1 font-body text-body">{decidedAction.description}</dd>
                    <dt className="mt-2 font-body text-caption text-text-secondary">
                      {threadCopy.approval.previousPlan}
                    </dt>
                    <dd className="mt-1 font-body text-body">{previous.description}</dd>
                  </div>
                ) : null}
                {amountChanged ? (
                  <div>
                    <dt className="font-body text-caption text-text-secondary">
                      {threadCopy.approval.updatedAmount}
                    </dt>
                    <dd className="mt-1 font-body text-body">
                      {formatCost(decidedAction.costCents, locale)}
                    </dd>
                    <dt className="mt-2 font-body text-caption text-text-secondary">
                      {threadCopy.approval.previousAmount}
                    </dt>
                    <dd className="mt-1 font-body text-body">
                      {formatCost(previous.costCents, locale)}
                    </dd>
                  </div>
                ) : null}
              </dl>
            </Alert>
          )
        ) : null}
        {decision === "denied" ? (
          <Alert tone="warning" title={threadCopy.approval.denied} />
        ) : null}

        {decision === null && editing && !isExpired ? (
          <form
            className="flex flex-col gap-3 rounded-md border border-border bg-surface p-3"
            onSubmit={(event) => {
              event.preventDefault();
              submitEdit();
            }}
          >
            <div>
              <h3 className="font-display text-heading-2">{threadCopy.approval.editTitle}</h3>
              <p className="mt-1 max-w-prose font-body text-body text-text-secondary">
                {threadCopy.approval.editIntro}
              </p>
            </div>
            <TextAreaField
              label={threadCopy.approval.editPlan}
              value={plan}
              onChange={(event) => {
                setPlan(event.target.value);
                if (editError !== null) setEditError(null);
              }}
              error={
                editError === threadCopy.approval.editPlanEmpty ||
                editError === threadCopy.approval.editPlanTooLong
                  ? editError
                  : undefined
              }
              rows={3}
              maxLength={500}
              disabled={deciding}
            />
            <TextField
              label={threadCopy.approval.editAmount}
              hint={threadCopy.approval.editAmountHint}
              value={amount}
              onChange={(event) => {
                setAmount(event.target.value);
                if (editError !== null) setEditError(null);
              }}
              error={editError === threadCopy.approval.editAmountInvalid ? editError : undefined}
              type="number"
              inputMode="decimal"
              min="0"
              step="0.01"
              disabled={deciding}
            />
            {editError === threadCopy.approval.editNoChange ? (
              <p className="font-body text-caption text-crimson-700" role="alert">
                {editError}
              </p>
            ) : null}
            <div className="flex flex-wrap gap-2">
              <Button type="submit" loading={deciding} disabled={deciding}>
                {threadCopy.approval.editApprove}
              </Button>
              <Button
                variant="outline"
                disabled={deciding}
                onClick={() => {
                  setEditing(false);
                  setPlan(action.description);
                  setAmount(amountInputValue(action.costCents));
                  setEditError(null);
                }}
              >
                {threadCopy.approval.editCancel}
              </Button>
            </div>
          </form>
        ) : null}

        {decision === null && !editing && !isExpired ? (
          <div className="flex flex-wrap gap-2">
            <Button
              loading={deciding}
              disabled={deciding}
              onClick={() => onDecide("approved")}
            >
              {threadCopy.approval.approve}
            </Button>
            <Button variant="secondary" disabled={deciding} onClick={() => setEditing(true)}>
              {threadCopy.approval.edit}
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

        {decision === null && !editing && isExpired ? (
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

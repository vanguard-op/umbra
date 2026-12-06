"use client";

/**
 * Screen 8's approval control (FEAT-007; Flow 3).
 *
 * The latest agent message is followed by this control. The sheet carries the action, cost, expiry,
 * and the three decisions; an edit sends only the fields the owner changed, and the result is
 * announced politely after the server confirms it.
 */
import { useRouter } from "next/navigation";
import { useEffect, useId, useState, useTransition } from "react";

import {
  Alert,
  Badge,
  Button,
  ButtonLink,
  Dialog,
  Field,
  Input,
  TextArea,
} from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import { decideThreadApproval, sendThreadMessage } from "./actions";
import { useOnline } from "../../friends/use-online";
import { threadCopy } from "./thread-copy";
import {
  actionCategoryLabel,
  failureMessage,
  formatCost,
  formatDateTime,
  isApprovalExpired,
  newIdempotencyKey,
  riskLabel,
  riskTone,
} from "./thread-format";
import type { ApprovalActionEdits, ApprovalDecision, ApprovalListItem } from "./thread-types";

export interface ThreadApprovalProps {
  readonly threadId: string;
  readonly item: ApprovalListItem;
  readonly locale: string;
  readonly timeZone: string;
  readonly initialNow: string;
}

function changedEdits(
  item: ApprovalListItem,
  plan: string,
  amount: string,
): ApprovalActionEdits | null {
  const edits: ApprovalActionEdits = {};
  const description = plan.trim();
  if (description.length === 0) return null;
  if (description !== item.action.description) edits.description = description;

  const parsed = Number.parseFloat(amount);
  if (!Number.isFinite(parsed) || parsed < 0) return null;
  const costCents = Math.round(parsed * 100);
  if (costCents !== item.action.costCents) edits.costCents = costCents;

  return edits.description === undefined && edits.costCents === undefined ? null : edits;
}

export function ThreadApproval({
  threadId,
  item,
  locale,
  timeZone,
  initialNow,
}: ThreadApprovalProps) {
  const router = useRouter();
  const telemetry = useTelemetry();
  const online = useOnline();
  const [now, setNow] = useState(() => Date.parse(initialNow));
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [plan, setPlan] = useState(item.action.description);
  const [amount, setAmount] = useState(String(item.action.costCents / 100));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [planError, setPlanError] = useState<string | null>(null);
  const [amountError, setAmountError] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<ApprovalDecision | null>(null);
  const [freshSent, setFreshSent] = useState(false);
  const [, startTransition] = useTransition();
  const formId = useId();

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  const expired = isApprovalExpired(item.approval, now);

  function refresh() {
    startTransition(() => {
      router.refresh();
    });
  }

  async function decide(status: "approved" | "denied") {
    setError(null);
    setPlanError(null);
    setAmountError(null);

    let edits: ApprovalActionEdits | undefined;
    if (status === "approved" && editing) {
      const description = plan.trim();
      if (description.length === 0) {
        setPlanError(threadCopy.approval.editPlanEmpty);
        return;
      }
      if (description.length > 500) {
        setPlanError(threadCopy.approval.editPlanTooLong);
        return;
      }
      const parsed = Number.parseFloat(amount);
      if (!Number.isFinite(parsed) || parsed < 0) {
        setAmountError(threadCopy.approval.editAmountInvalid);
        return;
      }
      const changed = changedEdits(item, plan, amount);
      if (changed === null) {
        setError(threadCopy.approval.editNoChange);
        return;
      }
      edits = changed;
    }

    setBusy(true);
    const result = await decideThreadApproval({
      threadId,
      approvalId: item.approval.id,
      status,
      idempotencyKey: newIdempotencyKey(),
      ...(edits === undefined ? {} : { edits }),
    });
    setBusy(false);

    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }

    telemetry.dispatch(
      status === "approved" ? "action_approved" : "action_denied",
      { category: item.action.category, riskLevel: item.action.riskLevel },
    );
    setOutcome(result.data);
    setOpen(false);
    setEditing(false);
    refresh();
  }

  async function requestFresh() {
    setBusy(true);
    setError(null);
    const result = await sendThreadMessage({
      threadId,
      body: threadCopy.approval.freshMessage,
      idempotencyKey: newIdempotencyKey(),
    });
    setBusy(false);
    if (!result.ok) {
      setError(failureMessage(result.failure));
      return;
    }
    setFreshSent(true);
    refresh();
  }

  if (outcome !== null) {
    const edited = outcome.previousAction !== undefined;
    return (
      <section aria-labelledby="thread-approval-result" className="flex flex-col gap-3">
        <Alert
          tone="success"
          title={
            edited
              ? threadCopy.approval.edited
              : outcome.approval.status === "denied"
                ? threadCopy.approval.denied
                : threadCopy.approval.approved
          }
        >
          {edited ? (
            <dl className="flex flex-col gap-2">
              <div>
                <dt className="text-caption text-text-secondary">
                  {threadCopy.approval.updatedPlan}
                </dt>
                <dd>{outcome.action.description}</dd>
              </div>
              <div>
                <dt className="text-caption text-text-secondary">
                  {threadCopy.approval.previousPlan}
                </dt>
                <dd>{outcome.previousAction?.description}</dd>
              </div>
            </dl>
          ) : (
            item.action.description
          )}
        </Alert>
        <div className="flex flex-wrap gap-2">
          <ButtonLink
            variant="outline"
            href={`/activity/${outcome.action.id}`}
          >
            {threadCopy.approval.viewDetail}
          </ButtonLink>
          <ButtonLink variant="ghost" href="/activity">
            {threadCopy.approval.viewLog}
          </ButtonLink>
        </div>
      </section>
    );
  }

  return (
    <section
      id="thread-approval"
      aria-labelledby="thread-approval-heading"
      className="flex flex-col gap-4 rounded-md border border-dusk-300 bg-dusk-100 p-5 text-dusk-900 tablet:p-6"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-mono text-caption text-dusk-700">
          {threadCopy.approval.regionLabel}
        </p>
        <time
          dateTime={item.approval.expiresAt}
          className="font-mono text-caption text-dusk-900"
        >
          {threadCopy.approval.expires}{" "}
          {formatDateTime(item.approval.expiresAt, locale, timeZone)}
        </time>
      </div>

      <h2 id="thread-approval-heading" className="text-heading-1 text-dusk-900">
        {expired ? threadCopy.approval.expiredTitle : threadCopy.approval.title}
      </h2>

      {expired ? (
        <div className="flex flex-col gap-3">
          <p className="text-body text-dusk-900">{threadCopy.approval.expiredBody}</p>
          {freshSent ? (
            <p role="status" aria-live="polite" className="text-body text-sage-900">
              {threadCopy.approval.freshSent}
            </p>
          ) : (
            <div>
              <Button
                variant="outline"
                isPending={busy}
                disabled={!online}
                onClick={() => void requestFresh()}
              >
                {threadCopy.approval.requestFresh}
              </Button>
            </div>
          )}
        </div>
      ) : (
        <>
          <p className="text-body text-dusk-900">{threadCopy.approval.body}</p>

          <div className="flex flex-col gap-2 border-t border-dusk-300 pt-4">
            <p className="text-body-lg text-text-primary">{item.action.description}</p>
            <div className="flex flex-wrap items-center gap-3">
              <Badge tone={riskTone(item.action.riskLevel)}>
                {riskLabel(item.action.riskLevel)}
              </Badge>
              <span className="text-caption text-text-secondary">
                {actionCategoryLabel(item.action.category)}
              </span>
              <span className="font-mono text-caption text-text-primary">
                {formatCost(item.action.costCents, locale)}
              </span>
            </div>
          </div>

          <div>
            <Button onClick={() => setOpen(true)} disabled={!online}>
              {threadCopy.approval.review}
            </Button>
          </div>
          {online ? null : (
            <p className="text-caption text-dusk-900">{threadCopy.header.connectToChange}</p>
          )}
        </>
      )}

      {error === null ? null : (
        <Alert tone="error" title={threadCopy.actions.generic}>
          {error}
        </Alert>
      )}

      <Dialog
        open={open}
        onClose={() => {
          if (busy) return;
          setOpen(false);
          setEditing(false);
          setError(null);
        }}
        title={threadCopy.approval.title}
        description={threadCopy.approval.body}
        dismissLabel={threadCopy.approval.editCancel}
        footer={
          editing ? (
            <>
              <Button
                variant="ghost"
                disabled={busy}
                onClick={() => {
                  setEditing(false);
                  setPlan(item.action.description);
                  setAmount(String(item.action.costCents / 100));
                  setError(null);
                  setPlanError(null);
                  setAmountError(null);
                }}
              >
                {threadCopy.approval.editCancel}
              </Button>
              <Button
                form={formId}
                type="submit"
                isPending={busy}
                disabled={!online}
              >
                {threadCopy.approval.editApprove}
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" disabled={busy} onClick={() => void decide("denied")}>
                {threadCopy.approval.deny}
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                onClick={() => {
                  setEditing(true);
                  setPlan(item.action.description);
                  setAmount(String(item.action.costCents / 100));
                  setError(null);
                  setPlanError(null);
                  setAmountError(null);
                }}
              >
                {threadCopy.approval.edit}
              </Button>
              <Button isPending={busy} disabled={!online} onClick={() => void decide("approved")}>
                {threadCopy.approval.approve}
              </Button>
            </>
          )
        }
      >
        {error === null ? null : <Alert tone="error">{error}</Alert>}

        <dl className="grid grid-cols-1 gap-2 text-body phablet:grid-cols-2">
          <div>
            <dt className="text-caption text-text-secondary">{threadCopy.approval.category}</dt>
            <dd>{actionCategoryLabel(item.action.category)}</dd>
          </div>
          <div>
            <dt className="text-caption text-text-secondary">{threadCopy.approval.risk}</dt>
            <dd>{riskLabel(item.action.riskLevel)}</dd>
          </div>
          <div>
            <dt className="text-caption text-text-secondary">{threadCopy.approval.cost}</dt>
            <dd className="font-mono">{formatCost(item.action.costCents, locale)}</dd>
          </div>
          <div>
            <dt className="text-caption text-text-secondary">{threadCopy.approval.expires}</dt>
            <dd>{formatDateTime(item.approval.expiresAt, locale, timeZone)}</dd>
          </div>
        </dl>

        <p className="text-body-lg text-text-primary">{item.action.description}</p>

        {editing ? (
          <form
            noValidate
            id={formId}
            className="flex flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault();
              void decide("approved");
            }}
          >
            <p className="text-body text-text-secondary">{threadCopy.approval.editIntro}</p>
            <Field
              id={`${formId}-plan`}
              label={threadCopy.approval.editPlan}
              {...(planError === null ? {} : { error: planError })}
            >
              {(control) => (
                <TextArea
                  {...control}
                  value={plan}
                  onChange={(event) => {
                    setPlan(event.target.value);
                    setPlanError(null);
                  }}
                  maxLength={500}
                />
              )}
            </Field>
            <Field
              id={`${formId}-amount`}
              label={threadCopy.approval.editAmount}
              hint={threadCopy.approval.editAmountHint}
              {...(amountError === null ? {} : { error: amountError })}
            >
              {(control) => (
                <Input
                  {...control}
                  type="number"
                  inputMode="decimal"
                  min="0"
                  step="0.01"
                  value={amount}
                  onChange={(event) => {
                    setAmount(event.target.value);
                    setAmountError(null);
                  }}
                />
              )}
            </Field>
          </form>
        ) : null}

        {online ? null : (
          <p role="status" className="text-caption text-text-secondary">
            {threadCopy.header.connectToChange}
          </p>
        )}
      </Dialog>
    </section>
  );
}

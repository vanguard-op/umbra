"use client";

/**
 * Screen 16's undo control (FEAT-008; C-001 `undoAction`).
 *
 * The control is only offered for an executed, reversible action. The write blocks a second
 * submission while it is in flight, announces the result politely after the server confirms it,
 * and never claims success before then. A rejected undo leaves the action recorded as executed.
 */
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, Button, Card } from "../../../../components/primitives";
import { useTelemetry } from "../../../../lib/telemetry";

import { actionDetailCopy } from "../copy";
import type { ActionRecord } from "../format";
import type { UndoActionInput, UndoActionResult } from "./actions";
import type { ActionErrorCode } from "../../settings/types";
import { useOnline } from "../../home/notices";

export interface UndoControlProps {
  readonly actionId: string;
  readonly category: ActionRecord["category"];
  readonly status: string;
  readonly reversible: boolean;
  /** The merchant a purchase paid; named in the manual path when Stripe will not refund. */
  readonly merchant?: string;
  readonly onUndo: (input: UndoActionInput) => Promise<UndoActionResult>;
}

function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `undo-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

function failureMessage(code: ActionErrorCode): string {
  switch (code) {
    case "unauthenticated":
      return actionDetailCopy.undo.failure.signedOut;
    case "conflict":
      return actionDetailCopy.undo.failure.conflict;
    case "forbidden":
      return actionDetailCopy.undo.failure.forbidden;
    case "not_found":
      return actionDetailCopy.undo.failure.notFound;
    case "rate_limited":
      return actionDetailCopy.undo.failure.rateLimited;
    case "network":
      return actionDetailCopy.undo.failure.offline;
    default:
      return actionDetailCopy.undo.failure.generic;
  }
}

export function UndoControl({
  actionId,
  category,
  status,
  reversible,
  merchant,
  onUndo,
}: UndoControlProps) {
  const router = useRouter();
  const telemetry = useTelemetry();
  const online = useOnline();
  const [pending, setPending] = useState(false);
  const [undone, setUndone] = useState(false);
  const [failure, setFailure] = useState<ActionErrorCode | null>(null);

  const alreadyUndone = undone || status === "undone";
  const executed = status === "executed";
  const purchase = category === "purchase";

  async function undo(): Promise<void> {
    if (pending) return;
    setPending(true);
    setFailure(null);
    const result = await onUndo({ actionId, idempotencyKey: newIdempotencyKey() });
    setPending(false);
    if (!result.ok) {
      setFailure(result.code);
      return;
    }
    setUndone(true);
    // EVT-019: the owner reversed an executed action.
    telemetry.dispatch("action_undone", { category, status: "undone" });
    router.refresh();
  }

  return (
    <Card as="section" className="flex flex-col gap-4">
      <h2 id="action-undo-heading" className="font-display text-heading-2 text-text-primary">
        {actionDetailCopy.undo.heading}
      </h2>

      {alreadyUndone ? (
        <Alert
          tone="success"
          title={
            purchase
              ? actionDetailCopy.undo.purchaseRefundedTitle
              : actionDetailCopy.undo.undoneTitle
          }
        >
          {purchase
            ? actionDetailCopy.undo.purchaseRefundedBody
            : actionDetailCopy.undo.undoneBody}
        </Alert>
      ) : status === "authenticating" ? (
        <Alert tone="info" title={actionDetailCopy.undo.authenticatingTitle}>
          {actionDetailCopy.undo.authenticatingBody}
        </Alert>
      ) : status === "denied" ? (
        <Alert tone="info" title={actionDetailCopy.undo.deniedTitle}>
          {actionDetailCopy.undo.deniedBody}
        </Alert>
      ) : executed && reversible ? (
        <>
          <p className="text-body text-text-secondary">
            {purchase
              ? actionDetailCopy.undo.purchaseBody
              : actionDetailCopy.undo.body}
          </p>

          {failure === null ? null : (
            <Alert tone="error" title={actionDetailCopy.undo.failureTitle}>
              <div className="flex flex-col gap-1">
                <p>{failureMessage(failure)}</p>
                <p>
                  {purchase
                    ? actionDetailCopy.undo.purchaseFailureBody
                    : actionDetailCopy.undo.failureBody}
                </p>
              </div>
            </Alert>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button
              variant="primary"
              isPending={pending}
              disabled={!online}
              onClick={() => void undo()}
            >
              {pending
                ? actionDetailCopy.undo.submitting
                : actionDetailCopy.undo.action}
            </Button>
            {online ? null : (
              <p className="text-caption text-text-secondary">
                {actionDetailCopy.undo.offline}
              </p>
            )}
          </div>
        </>
      ) : executed ? (
        <Alert
          tone="warning"
          title={
            purchase
              ? actionDetailCopy.undo.notReversiblePurchaseTitle
              : actionDetailCopy.undo.notReversibleTitle
          }
        >
          {purchase
            ? actionDetailCopy.undo.notReversiblePurchaseBody(merchant)
            : actionDetailCopy.undo.notReversibleBody}
        </Alert>
      ) : (
        <div className="flex flex-col gap-1">
          <p className="text-body text-text-primary">
            {actionDetailCopy.undo.notExecutedTitle}
          </p>
          <p className="text-body text-text-secondary">
            {actionDetailCopy.undo.notExecutedBody}
          </p>
        </div>
      )}
    </Card>
  );
}

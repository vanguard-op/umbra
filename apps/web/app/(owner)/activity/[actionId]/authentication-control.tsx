"use client";

/**
 * Screen 16's Stripe authentication handoff (FEAT-006, NFR-040; C-001 createActionAuthentication).
 *
 * The handoff is requested at tap time, so the capability URL is never prefetched, cached, or held
 * in state after the browser leaves the page. Nothing here claims the charge succeeded: the action
 * moves to executed only after Stripe reports success, and an abandoned or expired step charges
 * nothing.
 */
import { useState } from "react";

import { Alert, Button, Surface } from "../../../../components/primitives";

import { actionDetailCopy } from "../copy";
import type {
  AuthenticationActionInput,
  AuthenticationActionResult,
} from "./actions";
import type { ActionErrorCode } from "../../settings/types";
import { useOnline } from "../../home/notices";

export interface AuthenticationControlProps {
  readonly actionId: string;
  readonly merchant: string;
  readonly amountLabel: string;
  readonly onContinue: (
    input: AuthenticationActionInput,
  ) => Promise<AuthenticationActionResult>;
}

function failureMessage(code: ActionErrorCode): string {
  switch (code) {
    case "unauthenticated":
      return actionDetailCopy.summary.authenticate.failure.signedOut;
    case "conflict":
      return actionDetailCopy.summary.authenticate.failure.conflict;
    case "forbidden":
      return actionDetailCopy.summary.authenticate.failure.forbidden;
    case "not_found":
      return actionDetailCopy.summary.authenticate.failure.notFound;
    case "rate_limited":
      return actionDetailCopy.summary.authenticate.failure.rateLimited;
    case "network":
      return actionDetailCopy.summary.authenticate.failure.offline;
    default:
      return actionDetailCopy.summary.authenticate.failure.generic;
  }
}

export function AuthenticationControl({
  actionId,
  merchant,
  amountLabel,
  onContinue,
}: AuthenticationControlProps) {
  const online = useOnline();
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<ActionErrorCode | null>(null);

  async function openHandoff(): Promise<void> {
    if (pending) return;
    setPending(true);
    setFailure(null);
    const result = await onContinue({ actionId });
    if (!result.ok) {
      setPending(false);
      setFailure(result.code);
      return;
    }
    // A capability URL on Stripe's origin, never an in-app route: the step leaves the app and
    // Stripe returns the owner to this action when it settles.
    window.location.assign(result.url);
  }

  return (
    <Surface tone="tint" rounded="md" className="flex flex-col gap-4 p-4 tablet:p-5">
      <div className="flex flex-col gap-1">
        <h3 className="font-display text-heading-2 text-dusk-900">
          {actionDetailCopy.summary.authenticate.heading}
        </h3>
        <p className="text-body text-dusk-900">
          {actionDetailCopy.summary.authenticate.body}
        </p>
      </div>

      <dl className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
        <div className="flex flex-col gap-0.5">
          <dt className="text-caption text-dusk-700">
            {actionDetailCopy.summary.pendingCharge}
          </dt>
          <dd className="font-mono text-body-lg text-dusk-900">{amountLabel}</dd>
        </div>
        <div className="flex flex-col gap-0.5">
          <dt className="text-caption text-dusk-700">
            {actionDetailCopy.parameters.merchant}
          </dt>
          <dd className="text-body text-dusk-900">{merchant}</dd>
        </div>
      </dl>

      <p className="text-caption text-dusk-700">
        {actionDetailCopy.summary.pendingNote}
      </p>

      {failure === null ? null : (
        <Alert
          tone="error"
          title={actionDetailCopy.summary.authenticate.failureTitle}
        >
          {failureMessage(failure)}
        </Alert>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="primary"
          isPending={pending}
          disabled={!online}
          onClick={() => void openHandoff()}
        >
          {pending
            ? actionDetailCopy.summary.authenticate.submitting
            : actionDetailCopy.summary.authenticate.action}
        </Button>
        {online ? null : (
          <p className="text-caption text-dusk-700">
            {actionDetailCopy.summary.authenticate.offline}
          </p>
        )}
      </div>
    </Surface>
  );
}

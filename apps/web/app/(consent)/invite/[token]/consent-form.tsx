"use client";

import { useState, useTransition } from "react";

import { Alert, Button } from "../../../../components/primitives";

import { ConsentChoiceField } from "../../../(owner)/friends/consent-choice";
import { ConsentDetails } from "../../../(owner)/friends/consent-details";
import type { ConsentChoice } from "../../../(owner)/friends/copy";
import type { ActionFailureCode } from "../../../(owner)/friends/action-types";
import { initials, newIdempotencyKey } from "../../../(owner)/friends/format";
import { useOnline } from "../../../(owner)/friends/use-online";

import { declineInviteAction, resolveInviteAction } from "./consent-actions";
import { consentRouteCopy } from "./copy";
import { SwitchAccountButton } from "./switch-account-button";

export interface ConsentFormProps {
  token: string;
  inviterName: string;
  currentName?: string;
  returnTo: string;
}

/**
 * The consent step on the public invite route (Flow 2, steps 5–7).
 *
 * One-time consent starts selected (R-003). The idempotency key changes only when the recipient
 * changes the scope, so a retry of the same decision replays rather than resolving a second time.
 * Accepting resolves the invitation and completes the friendship; declining consumes the link and
 * closes the request.
 */
export function ConsentForm({ token, inviterName, currentName, returnTo }: ConsentFormProps) {
  const [consent, setConsent] = useState<ConsentChoice>("one_time");
  const [idempotencyKey, setIdempotencyKey] = useState(newIdempotencyKey);
  const [failure, setFailure] = useState<ActionFailureCode | null>(null);
  const [pending, startTransition] = useTransition();
  const online = useOnline();

  const choose = (choice: ConsentChoice) => {
    setConsent(choice);
    setIdempotencyKey(newIdempotencyKey());
    setFailure(null);
  };

  const decide = (accept: boolean) => {
    setFailure(null);
    startTransition(async () => {
      try {
        const result = accept
          ? await resolveInviteAction({
              token,
              shadowConsent: consent,
              idempotencyKey,
            })
          : await declineInviteAction({ token, idempotencyKey });
        if (!result.ok) setFailure(result.code);
      } catch {
        setFailure("error");
      }
    });
  };

  const disabled = pending || !online;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center gap-3 rounded-md border border-border bg-surface-secondary p-4">
        <span
          aria-hidden="true"
          className="flex size-12 shrink-0 items-center justify-center rounded-full bg-dusk-100 font-body text-label font-medium text-dusk-700"
        >
          {initials(inviterName)}
        </span>
        <p className="min-w-0 font-body text-body font-medium text-text-primary">
          {inviterName}
        </p>
      </div>

      <ConsentChoiceField
        value={consent}
        onChange={choose}
        legend={consentRouteCopy.consent.legend}
        disabled={disabled}
      />

      {online ? null : (
        <Alert tone="warning" title={consentRouteCopy.offline.title}>
          {consentRouteCopy.offline.body}
        </Alert>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Button onClick={() => decide(true)} loading={pending} disabled={disabled}>
          {consentRouteCopy.consent.accept}
        </Button>
        <Button variant="ghost" onClick={() => decide(false)} disabled={disabled}>
          {consentRouteCopy.consent.decline}
        </Button>
        <ConsentDetails trigger={consentRouteCopy.consent.details} />
      </div>

      {failure === null ? null : (
        <Alert tone="danger" title={consentRouteCopy.actionErrors[failure]} />
      )}

      {currentName === undefined ? null : (
        <p className="font-body text-caption text-text-secondary">
          {consentRouteCopy.consent.signedInAs(currentName)}
        </p>
      )}
      {currentName === undefined ? null : (
        <SwitchAccountButton returnTo={returnTo} label={consentRouteCopy.consent.switch} />
      )}
    </div>
  );
}

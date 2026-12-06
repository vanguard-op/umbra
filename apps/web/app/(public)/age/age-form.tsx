"use client";

import { useRouter } from "next/navigation";
import { useState, useSyncExternalStore } from "react";

import { Alert, Button, ButtonLink } from "@/components/primitives";
import { focusRing } from "@/components/primitives/focus";
import { cx } from "@/lib/cn";

import { getOnboardingCopy } from "../onboarding-copy";
import { submitAgeAttestation, type AgeFailureCode } from "./actions";

export interface AgeFormProps {
  /** A signed-in account whose attestation has not been recorded (Screen 2, Pending account). */
  readonly pending?: boolean;
  /** A safe internal route to return to after the attestation succeeds. */
  readonly next?: string;
}

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const onlineSnapshot = (): boolean => navigator.onLine;
const serverSnapshot = (): boolean => true;

function withNext(destination: string, next: string | undefined): string {
  if (next === undefined) return destination;
  return `${destination}?next=${encodeURIComponent(next)}`;
}

/**
 * Screen 2's confirmation control (FEAT-001, Flow 1).
 *
 * An empty statement keeps Continue disabled; a false statement replaces the form with the age
 * floor, which has no forward action. Every failed write keeps the checked statement and offers a
 * retry, and the offline state disables the write with its reason instead of silently doing
 * nothing.
 */
export function AgeForm({ pending = false, next }: AgeFormProps) {
  const copy = getOnboardingCopy();
  const router = useRouter();
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  const [confirmed, setConfirmed] = useState(false);
  const [underAge, setUnderAge] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState<AgeFailureCode | null>(null);

  if (underAge) {
    return (
      <div className="flex flex-col gap-5">
        <Alert tone="warning" title={copy.age.underAgeTitle}>
          {copy.age.underAgeBody}
        </Alert>
        <div>
          <ButtonLink href="/welcome?under_age=1" variant="outline">
            {copy.age.underAgeBack}
          </ButtonLink>
        </div>
      </div>
    );
  }

  const submit = async () => {
    if (!confirmed || busy || !online) return;
    setBusy(true);
    setFailure(null);
    const outcome = await submitAgeAttestation(true);
    setBusy(false);
    if (outcome.ok) {
      // A pending account finishes here and returns to the route it was blocked from; a public
      // visitor carries the same target into Create Account and then through onboarding.
      router.push(pending && next !== undefined ? next : withNext(outcome.destination, next));
      return;
    }
    setFailure(outcome.code);
    if (outcome.code === "under_age") setUnderAge(true);
  };

  return (
    <form
      noValidate
      className="flex flex-col gap-6"
      onSubmit={(event) => {
        event.preventDefault();
        void submit();
      }}
    >
      <div className="flex flex-col gap-2 border-l-2 border-dusk-300 pl-4">
        <h2 className="text-heading-2 text-text-primary">{copy.age.whyTitle}</h2>
        <p className="text-body text-text-secondary">{copy.age.whyBody}</p>
      </div>

      <label
        className={cx(
          "flex min-h-button-height cursor-pointer items-start gap-3 rounded-md border border-border bg-surface p-4 transition-colors duration-150 motion-reduce:transition-none hover:bg-surface-secondary",
          focusRing,
        )}
      >
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(event) => setConfirmed(event.target.checked)}
          className={cx("mt-1 size-5 shrink-0 rounded-sm accent-dusk-700", focusRing)}
        />
        <span className="text-body text-text-primary">{copy.age.confirmation}</span>
      </label>

      {failure === null ? null : (
        <Alert
          tone="error"
          title={copy.age.errorTitle}
          action={
            <Button variant="outline" onClick={() => void submit()} disabled={busy || !online}>
              {copy.common.retry}
            </Button>
          }
        >
          {failure === "network" ? copy.common.networkError : copy.age.errorBody}
        </Alert>
      )}

      {failure === null ? null : (
        <p className="text-caption text-text-secondary">
          <a
            href="mailto:support@umbra.app"
            className="text-text-secondary underline underline-offset-2 hover:text-text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
          >
            {copy.common.support}
          </a>
        </p>
      )}

      {online ? null : (
        <Alert tone="info" title={copy.welcome.offlineTitle}>
          {copy.welcome.offlineBody}
        </Alert>
      )}

      <div className="flex flex-col gap-3 tablet:flex-row-reverse tablet:justify-end">
        <Button
          type="submit"
          isPending={busy}
          disabled={!confirmed || !online}
          className="w-full tablet:w-auto"
        >
          {copy.age.continue}
        </Button>
        <Button
          type="button"
          variant="ghost"
          onClick={() => setUnderAge(true)}
          className="w-full tablet:w-auto"
        >
          {copy.age.underAgeAction}
        </Button>
      </div>
    </form>
  );
}

"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, Button, Card } from "../../../components/primitives";

import { ActionLink } from "../action-link";
import { getOnboardingCopy } from "../onboarding-copy";

import { submitAgeAttestation } from "./actions";

export interface AgeFormProps {
  /** A signed-in account without a recorded attestation (Screen 2 Pending account). */
  pending: boolean;
  locale?: string;
}

function errorCopy(code: string, copy: ReturnType<typeof getOnboardingCopy>): string {
  switch (code) {
    case "network":
      return copy.common.networkError;
    case "rate_limited":
      return copy.common.rateLimited;
    case "unauthenticated":
      return copy.common.sessionExpired;
    default:
      return copy.age.errorBody;
  }
}

/**
 * Age Attestation form (Screen 2, FEAT-001, EVT-002).
 *
 * The confirmation starts unchecked and Continue stays disabled until it is ticked. A false
 * statement is sent to the gateway so the age floor is recorded rather than guessed locally; the
 * screen then shows the declared "Under age" notice with no way forward.
 */
export function AgeForm({ pending, locale }: AgeFormProps) {
  const copy = getOnboardingCopy(locale);
  const router = useRouter();
  const [checked, setChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [underAge, setUnderAge] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (isAdult: boolean) => {
    setSubmitting(true);
    setError(null);
    try {
      const outcome = await submitAgeAttestation(isAdult);
      if (outcome.ok) {
        router.push(outcome.destination);
        router.refresh();
        return;
      }
      if (outcome.code === "under_age") {
        setUnderAge(true);
        return;
      }
      setError(errorCopy(outcome.code, copy));
    } catch {
      setError(copy.age.errorBody);
    } finally {
      setSubmitting(false);
    }
  };

  if (underAge) {
    return (
      <Card className="flex flex-col items-start gap-4">
        <h2 className="font-display text-heading-1 text-text-primary">
          {copy.age.underAgeTitle}
        </h2>
        <p className="text-body text-text-secondary">{copy.age.underAgeBody}</p>
        <ActionLink href="/welcome?ageFloor=1" variant="secondary">
          {copy.age.underAgeBack}
        </ActionLink>
      </Card>
    );
  }

  return (
    <div className="mx-auto grid w-full max-w-5xl gap-6 tablet:max-w-2xl desktop:max-w-5xl desktop:grid-cols-3 desktop:items-start desktop:gap-8">
      <div className="flex flex-col gap-4 desktop:col-span-2">
        <h1 className="text-balance font-display text-display-2 text-text-primary">
          {pending ? copy.age.pendingTitle : copy.age.title}
        </h1>
        <p className="max-w-prose text-pretty text-body-lg text-text-secondary">
          {pending ? copy.age.pendingBody : copy.age.lede}
        </p>

        <div className="mt-2 border-t border-border pt-5">
          <h2 className="font-display text-heading-2 text-text-primary">{copy.age.whyTitle}</h2>
          <p className="mt-2 max-w-prose text-body text-text-secondary">{copy.age.whyBody}</p>
        </div>
      </div>

      <Card className="flex flex-col gap-5 desktop:col-span-1">
        {error === null ? null : (
          <Alert
            tone="danger"
            title={copy.age.errorTitle}
            action={
              <div className="flex flex-wrap items-center gap-3">
                <Button
                  variant="secondary"
                  onClick={() => {
                    void submit(checked);
                  }}
                  loading={submitting}
                >
                  {copy.common.retry}
                </Button>
                <a
                  href="mailto:support@umbra.app"
                  className="font-body text-label text-text-secondary underline underline-offset-2 hover:text-text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dusk-500"
                >
                  {copy.common.support}
                </a>
              </div>
            }
          >
            {error}
          </Alert>
        )}

        <label className="flex min-h-12 cursor-pointer items-start gap-3 rounded-md border border-border p-3 hover:bg-surface-secondary has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-dusk-500">
          <input
            type="checkbox"
            checked={checked}
            disabled={submitting}
            onChange={(event) => setChecked(event.target.checked)}
            className="mt-1 size-5 shrink-0 accent-dusk-700"
          />
          <span className="text-body text-text-primary">{copy.age.confirmation}</span>
        </label>

        <div className="flex flex-col gap-3">
          <Button
            onClick={() => {
              void submit(true);
            }}
            loading={submitting}
            disabled={!checked}
            fullWidth
          >
            {copy.age.continue}
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              void submit(false);
            }}
            disabled={submitting}
            fullWidth
          >
            {copy.age.underAgeAction}
          </Button>
        </div>
      </Card>
    </div>
  );
}

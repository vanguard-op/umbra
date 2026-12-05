import Link from "next/link";

import { Alert, Skeleton } from "../../../../components/primitives";
import buttonStyles from "../../../../components/primitives/button.module.css";
import { cx } from "../../../../lib/cn";

import { consentRouteCopy } from "./copy";
import { ConsentForm } from "./consent-form";
import { SwitchAccountButton } from "./switch-account-button";

export type InviteConsentState = "signed-out" | "own" | "consent" | "invalid" | "error";

export interface InviteConsentViewProps {
  state: InviteConsentState;
  token: string;
  inviterName?: string;
  currentName?: string;
}

function invitationPath(token: string): string {
  return `/invite/${encodeURIComponent(token)}`;
}

function welcomeHref(token: string): string {
  return `/welcome?next=${encodeURIComponent(invitationPath(token))}`;
}

/**
 * The invite consent route's composition (Flow 2, steps 5–7; Screens 10 and 11 wording).
 *
 * It renders inside the minimal consent shell with no owner navigation, so a signed-out visitor can
 * read who invited them and continue into account creation or sign-in without seeing a shell that
 * assumes an account. The signed-in recipient gets the same consent choice Screen 10 offers.
 */
export function InviteConsentView({
  state,
  token,
  inviterName,
  currentName,
}: InviteConsentViewProps) {
  const returnTo = invitationPath(token);

  if (state === "invalid") {
    return (
      <div className="flex flex-col gap-4 py-8">
        <p className="font-mono text-caption uppercase text-text-secondary">
          {consentRouteCopy.eyebrow}
        </p>
        <h1 className="font-display text-display-2">{consentRouteCopy.invalid.title}</h1>
        <p className="font-body text-body-lg text-text-secondary">
          {consentRouteCopy.invalid.body}
        </p>
        <div>
          <Link
            href="/welcome"
            className={cx(buttonStyles.button, buttonStyles.secondary)}
          >
            {consentRouteCopy.invalid.action}
          </Link>
        </div>
      </div>
    );
  }

  if (state === "error") {
    return (
      <div className="flex flex-col gap-4 py-8">
        <p className="font-mono text-caption uppercase text-text-secondary">
          {consentRouteCopy.eyebrow}
        </p>
        <h1 className="font-display text-display-2">{consentRouteCopy.error.title}</h1>
        <Alert
          tone="danger"
          title={consentRouteCopy.error.body}
          action={
            <Link href={returnTo} className={cx(buttonStyles.button, buttonStyles.outline)}>
              {consentRouteCopy.error.retry}
            </Link>
          }
        />
      </div>
    );
  }

  const name = inviterName ?? "";
  const title =
    state === "own"
      ? consentRouteCopy.own.title
      : state === "consent"
        ? consentRouteCopy.consent.title(name)
        : consentRouteCopy.signedOut.title(name);
  const body =
    state === "own"
      ? consentRouteCopy.own.body
      : state === "consent"
        ? consentRouteCopy.consent.body
        : consentRouteCopy.signedOut.body;

  return (
    <div className="flex flex-col gap-6 py-8">
      <p className="font-mono text-caption uppercase text-text-secondary">
        {consentRouteCopy.eyebrow}
      </p>
      <h1 className="font-display text-display-2">{title}</h1>
      <p className="font-body text-body-lg text-text-secondary">{body}</p>

      {state === "own" ? (
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/friends/invite"
              className={cx(buttonStyles.button, buttonStyles.primary)}
            >
              {consentRouteCopy.own.action}
            </Link>
            <SwitchAccountButton
              returnTo={returnTo}
              label={consentRouteCopy.own.switch}
            />
          </div>
        </div>
      ) : state === "consent" ? (
        <ConsentForm
          token={token}
          inviterName={name}
          currentName={currentName}
          returnTo={returnTo}
        />
      ) : (
        <div className="flex flex-col gap-3">
          <div>
            <Link
              href={welcomeHref(token)}
              className={cx(buttonStyles.button, buttonStyles.primary)}
            >
              {consentRouteCopy.signedOut.action}
            </Link>
          </div>
          <p className="font-body text-caption text-text-secondary">
            {consentRouteCopy.signedOut.note}
          </p>
        </div>
      )}
    </div>
  );
}

/** The consent route's loading shape: eyebrow, headline, explanation, then the choice card. */
export function InviteConsentSkeleton() {
  return (
    <div className="flex flex-col gap-6 py-8" aria-busy="true">
      <p role="status" className="sr-only">
        {consentRouteCopy.loading}
      </p>
      <Skeleton className="h-4 w-24" />
      <Skeleton className="h-10 w-full max-w-md" />
      <Skeleton className="h-5 w-full" />
      <Skeleton className="h-5 w-2/3" />
      <Skeleton className="h-48 w-full" />
    </div>
  );
}

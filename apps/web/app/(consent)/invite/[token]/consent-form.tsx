"use client";

import { useRef, useState, useSyncExternalStore } from "react";

import { Alert, Button, ButtonLink } from "@/components/primitives";
import { focusRing } from "@/components/primitives/focus";
import { cx } from "@/lib/cn";

import type { ActionFailureCode } from "../../../(owner)/friends/action-types";
import { declineInviteAction, resolveInviteAction } from "./consent-actions";
import { consentRouteCopy } from "./copy";
import { formatInviteExpiry } from "./format";
import { SwitchAccountButton } from "./switch-account-button";

type ShadowConsent = "none" | "one_time" | "persistent";
type Decision = "accept" | "decline";

export interface ConsentFormProps {
  readonly token: string;
  readonly inviterName: string;
  readonly viewerName: string;
  readonly expiresAt: string;
}

const SCOPES: readonly ShadowConsent[] = ["one_time", "persistent", "none"];
const FATAL_CODES: ReadonlySet<ActionFailureCode> = new Set(["conflict", "expired"]);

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

function createIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

function errorCopy(code: ActionFailureCode): string {
  return consentRouteCopy.actionErrors[code];
}

/**
 * Screen 10's consent choice on the public invite route (FEAT-003, Flow 2).
 *
 * The disclosure and the choice own the screen. One-time consent is selected by default, each
 * scope keeps its own idempotency key so a retry replays instead of consuming the link twice, and
 * every failure maps to the route's declared error copy rather than provider text.
 */
export function ConsentForm({ token, inviterName, viewerName, expiresAt }: ConsentFormProps) {
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  const keys = useRef<Map<string, string>>(new Map());
  const [scope, setScope] = useState<ShadowConsent>("one_time");
  const [pending, setPending] = useState<Decision | null>(null);
  const [error, setError] = useState<ActionFailureCode | null>(null);

  const keyFor = (id: string): string => {
    const existing = keys.current.get(id);
    if (existing !== undefined) return existing;
    const created = createIdempotencyKey();
    keys.current.set(id, created);
    return created;
  };

  const decide = async (decision: Decision) => {
    if (pending !== null || !online) return;
    setPending(decision);
    setError(null);

    const result =
      decision === "accept"
        ? await resolveInviteAction({
            token,
            shadowConsent: scope,
            idempotencyKey: keyFor(`accept:${scope}`),
          })
        : await declineInviteAction({ token, idempotencyKey: keyFor("decline") });

    if (!result.ok) {
      setError(result.code);
      setPending(null);
    }
  };

  const fatal = error !== null && FATAL_CODES.has(error);
  const disabled = pending !== null || !online || fatal;

  return (
    <section className="flex flex-col gap-5 py-4 tablet:py-6">
      <div className="flex flex-col gap-3">
        <p className="text-caption text-text-secondary">{consentRouteCopy.eyebrow}</p>
        <h1 className="text-display-2 text-text-primary">
          {consentRouteCopy.consent.title(inviterName)}
        </h1>
        <p className="text-body-lg text-text-secondary">{consentRouteCopy.consent.body}</p>
      </div>

      <div className="flex flex-col gap-2 border-l-2 border-dusk-300 pl-4">
        <p className="text-caption text-text-secondary">{consentRouteCopy.consent.requestLabel}</p>
        <h2 className="font-display text-heading-2 text-text-primary">{inviterName}</h2>
        <p className="text-body text-text-secondary">
          {consentRouteCopy.consent.requestBody}
        </p>
      </div>

      <form
        noValidate
        className="flex flex-col gap-5"
        onSubmit={(event) => {
          event.preventDefault();
          void decide("accept");
        }}
      >
        <fieldset className="flex flex-col gap-3">
          <legend className="text-label text-text-primary">{consentRouteCopy.consent.legend}</legend>
          <div className="flex flex-col gap-2">
            {SCOPES.map((value) => {
              const option = consentRouteCopy.consent.scopes[value];
              const selected = scope === value;
              return (
                <label
                  key={value}
                  className={cx(
                    "flex min-h-button-height cursor-pointer items-start gap-3 rounded-md border p-3 transition-colors duration-150 motion-reduce:transition-none",
                    selected
                      ? "border-dusk-500 bg-dusk-100"
                      : "border-border bg-surface hover:bg-surface-secondary",
                  )}
                >
                  <input
                    type="radio"
                    name="shadow-consent"
                    value={value}
                    checked={selected}
                    disabled={disabled}
                    onChange={() => setScope(value)}
                    className={cx("mt-1 size-4 shrink-0 accent-dusk-700", focusRing)}
                  />
                  <span className="flex flex-col gap-1">
                    <span className="text-label text-text-primary">{option.label}</span>
                    <span className="text-caption text-text-secondary">{option.hint}</span>
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>

        {error === null ? null : (
          <Alert
            tone={error === "unavailable" || error === "offline" ? "warning" : "error"}
            title={
              error === "session"
                ? consentRouteCopy.actionErrors.session
                : fatal
                  ? consentRouteCopy.invalid.title
                  : consentRouteCopy.error.title
            }
            {...(fatal
              ? {
                  action: (
                    <ButtonLink href="/welcome" variant="outline">
                      {consentRouteCopy.invalid.action}
                    </ButtonLink>
                  ),
                }
              : error === "session"
                ? {
                    action: (
                      <ButtonLink
                        href={`/welcome?next=${encodeURIComponent(`/invite/${token}`)}`}
                        variant="outline"
                      >
                        {consentRouteCopy.actionErrors.sessionAction}
                      </ButtonLink>
                    ),
                  }
                : {})}
          >
            {fatal ? consentRouteCopy.invalid.body : errorCopy(error)}
          </Alert>
        )}

        {online ? null : (
          <Alert tone="info" title={consentRouteCopy.offline.title}>
            {consentRouteCopy.offline.body}
          </Alert>
        )}

        <div className="flex flex-col gap-3 tablet:flex-row-reverse tablet:justify-end">
          <Button
            type="submit"
            isPending={pending === "accept"}
            disabled={disabled}
            className="w-full tablet:w-auto"
          >
            {consentRouteCopy.consent.accept}
          </Button>
          <Button
            type="button"
            variant="outline"
            isPending={pending === "decline"}
            disabled={disabled}
            onClick={() => void decide("decline")}
            className="w-full tablet:w-auto"
          >
            {consentRouteCopy.consent.decline}
          </Button>
        </div>

        <details className="rounded-md border border-border bg-surface p-4">
          <summary
            className={cx(
              "flex min-h-button-height cursor-pointer items-center text-label text-text-primary",
              focusRing,
            )}
          >
            {consentRouteCopy.consent.details}
          </summary>
          <p className="pt-3 text-body text-text-secondary">
            {consentRouteCopy.consent.detailsBody(inviterName)}
          </p>
        </details>

        <p className="text-caption text-text-secondary">
          {consentRouteCopy.consent.expires(formatInviteExpiry(expiresAt))}
        </p>

        <div className="flex flex-col items-start gap-1 border-t border-border pt-4">
          <p className="text-caption text-text-secondary">
            {consentRouteCopy.consent.signedInAs(viewerName)}
          </p>
          <SwitchAccountButton
            returnTo={`/invite/${token}`}
            label={consentRouteCopy.consent.switch}
          />
        </div>
      </form>
    </section>
  );
}

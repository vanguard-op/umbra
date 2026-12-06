"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, useSyncExternalStore } from "react";

import { Alert, Button, ButtonLink, Field, Input } from "@/components/primitives";

import { getOnboardingCopy } from "../onboarding-copy";
import { signUpCopy } from "./copy";
import {
  beginRegistration,
  beginSignIn,
  completeRegistration,
  completeRegistrationWithCode,
  completeSignIn,
  completeSignInWithCode,
  sendRegistrationCode,
  sendSignInCode,
  type SignUpFailureCode,
} from "./actions";
import { createPasskey, getAssertion, passkeysAvailable } from "./webauthn";

export type SignUpMode = "create" | "sign-in";

export interface SignUpFormProps {
  readonly mode: SignUpMode;
  readonly next?: string;
  /** Screen 2's single-use token is present in the HttpOnly cookie for a create flow. */
  readonly attestationAvailable: boolean;
}

type Method = "passkey" | "code";
type CodeStage = "details" | "sent";

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/u;
const CODE_PATTERN = /^\d{6}$/u;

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

/** Keeps the invite or deep-link return path across the create-account branch of Flow 1. */
function nextStep(destination: string, next: string | undefined): string {
  if (next === undefined) return destination;
  return `${destination}?next=${encodeURIComponent(next)}`;
}

/**
 * Screen 3: Create Account, and the matching sign-in mode of the signed-out entry (FEAT-001,
 * Flow 1).
 *
 * One primary action owns the screen: create the account with a passkey, or finish with the
 * one-time code when a passkey cannot be used. Every failure keeps the entered address and offers
 * the declared recovery: a duplicate email switches to sign-in, an unsupported passkey switches to
 * the code, and a rejected or cancelled passkey can be retried or replaced by the code.
 */
export function SignUpForm({ mode: initialMode, next, attestationAvailable }: SignUpFormProps) {
  const copy = getOnboardingCopy();
  const router = useRouter();
  const online = useSyncExternalStore(subscribe, onlineSnapshot, serverSnapshot);
  const codeRef = useRef<HTMLInputElement>(null);

  const [mode, setMode] = useState<SignUpMode>(initialMode);
  const [method, setMethod] = useState<Method>("passkey");
  const [stage, setStage] = useState<CodeStage>("details");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [emailError, setEmailError] = useState<string | undefined>(undefined);
  const [codeError, setCodeError] = useState<string | undefined>(undefined);
  const [failure, setFailure] = useState<SignUpFailureCode | null>(null);
  const [unsupported, setUnsupported] = useState(false);
  const [canceled, setCanceled] = useState(false);
  const [codeSent, setCodeSent] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (stage === "sent") codeRef.current?.focus();
  }, [stage]);

  const resetFeedback = () => {
    setEmailError(undefined);
    setCodeError(undefined);
    setFailure(null);
    setCanceled(false);
  };

  const switchMode = () => {
    resetFeedback();
    setUnsupported(false);
    setStage("details");
    setCode("");
    setCodeSent(false);
    setMode((current) => (current === "create" ? "sign-in" : "create"));
  };

  const switchMethod = () => {
    resetFeedback();
    setStage("details");
    setCode("");
    setCodeSent(false);
    setUnsupported(false);
    setMethod((current) => (current === "passkey" ? "code" : "passkey"));
  };

  const handleFailure = (code: SignUpFailureCode) => {
    if (code === "validation") {
      setEmailError(copy.signUp.invalidEmail);
      return;
    }
    if (code === "code") {
      setCodeError(copy.signUp.codeInvalid);
      return;
    }
    setFailure(code);
  };

  const finish = (destination: string) => {
    if (mode === "create") {
      router.push(nextStep("/onboarding/profile", next));
      return;
    }
    router.push(destination);
  };

  const submitPasskey = async (address: string) => {
    if (!passkeysAvailable()) {
      setMethod("code");
      setUnsupported(true);
      return;
    }

    const challenge =
      mode === "create" ? await beginRegistration(address) : await beginSignIn(address);
    if (!challenge.ok) {
      handleFailure(challenge.code);
      return;
    }

    let credential: Record<string, unknown>;
    try {
      credential =
        mode === "create"
          ? { ...(await createPasskey(challenge.publicKey)) }
          : { ...(await getAssertion(challenge.publicKey)) };
    } catch {
      setCanceled(true);
      return;
    }

    const outcome =
      mode === "create"
        ? await completeRegistration({
            email: address,
            challengeId: challenge.challengeId,
            credential,
          })
        : await completeSignIn({
            challengeId: challenge.challengeId,
            credential,
            ...(next === undefined ? {} : { next }),
          });

    if (!outcome.ok) {
      handleFailure(outcome.code);
      return;
    }
    finish(outcome.destination);
  };

  const sendCode = async (address: string) => {
    if (!EMAIL_PATTERN.test(address)) {
      setEmailError(copy.signUp.invalidEmail);
      return;
    }
    const outcome =
      mode === "create"
        ? await sendRegistrationCode(address)
        : await sendSignInCode(address);
    if (!outcome.ok) {
      handleFailure(outcome.code);
      return;
    }
    setStage("sent");
    setCodeSent(true);
    setFailure(null);
  };

  const submitCode = async (address: string) => {
    if (!CODE_PATTERN.test(code.trim())) {
      setCodeError(copy.signUp.codeInvalid);
      return;
    }
    const outcome =
      mode === "create"
        ? await completeRegistrationWithCode({ email: address, code: code.trim() })
        : await completeSignInWithCode({
            email: address,
            code: code.trim(),
            ...(next === undefined ? {} : { next }),
          });

    if (!outcome.ok) {
      handleFailure(outcome.code);
      return;
    }
    finish(outcome.destination);
  };

  const submit = async () => {
    if (busy || !online) return;
    resetFeedback();

    const address = email.trim();
    if (!EMAIL_PATTERN.test(address)) {
      setEmailError(copy.signUp.invalidEmail);
      return;
    }

    setBusy(true);
    try {
      if (method === "passkey") {
        await submitPasskey(address);
        return;
      }
      if (stage === "details") {
        await sendCode(address);
        return;
      }
      await submitCode(address);
    } finally {
      setBusy(false);
    }
  };

  const primaryLabel =
    method === "code" && stage === "details"
      ? copy.signUp.sendCode
      : mode === "create"
        ? method === "code"
          ? copy.signUp.createWithCode
          : copy.signUp.createAccount
        : method === "code"
          ? copy.signUp.signInWithCode
          : copy.signUp.signIn;

  const attestationLink = `/age${next === undefined ? "" : `?next=${encodeURIComponent(next)}`}`;

  return (
    <section className="mx-auto flex w-full max-w-xl flex-col gap-7 py-4 tablet:py-6 desktop:py-8">
      <div className="flex flex-col gap-3">
        <p className="text-caption text-text-secondary">{copy.signUp.stepCount}</p>
        <h1 className="text-display-2 text-text-primary">
          {mode === "create" ? copy.signUp.title : copy.signUp.signInTitle}
        </h1>
        <p className="text-body-lg text-text-secondary">
          {mode === "create" ? copy.signUp.lede : copy.signUp.signInLede}
        </p>
      </div>

      {mode === "create" && !attestationAvailable ? (
        <Alert
          tone="warning"
          title={copy.signUp.attestationMissing}
          action={
            <>
              <ButtonLink href={attestationLink} variant="outline">
                {copy.signUp.attestationAction}
              </ButtonLink>
              <Button variant="ghost" onClick={switchMode}>
                {copy.signUp.signInInstead}
              </Button>
            </>
          }
        >
          {signUpCopy.attestationBody}
        </Alert>
      ) : (
        <form
          noValidate
          className="flex flex-col gap-5"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
        >
          <Field
            id="sign-up-email"
            label={copy.signUp.emailLabel}
            hint={copy.signUp.emailHint}
            {...(emailError === undefined ? {} : { error: emailError })}
          >
            {(control) => (
              <Input
                {...control}
                type="email"
                name="email"
                autoComplete="email"
                inputMode="email"
                placeholder={copy.signUp.emailPlaceholder}
                value={email}
                disabled={busy}
                onChange={(event) => {
                  setEmail(event.target.value);
                  if (emailError !== undefined) setEmailError(undefined);
                  if (stage === "sent") {
                    setStage("details");
                    setCodeSent(false);
                    setCode("");
                    setCodeError(undefined);
                  }
                }}
              />
            )}
          </Field>

          {method === "passkey" ? (
            <p className="text-caption text-text-secondary">{copy.signUp.passkeyNote}</p>
          ) : null}

          {unsupported ? (
            <Alert tone="info" title={copy.signUp.useEmailCode}>
              {copy.signUp.unsupportedNote}
            </Alert>
          ) : null}

          {canceled ? (
            <Alert
              tone="warning"
              title={copy.signUp.canceledTitle}
              action={
                <Button variant="outline" onClick={switchMethod} disabled={busy}>
                  {copy.signUp.useEmailCode}
                </Button>
              }
            >
              {copy.signUp.canceledBody}
            </Alert>
          ) : null}

          {codeSent ? (
            <Alert tone="success" title={copy.signUp.codeSentTitle}>
              {copy.signUp.codeSentBody(email.trim())}
            </Alert>
          ) : null}

          {method === "code" && stage === "sent" ? (
            <Field
              id="sign-up-code"
              label={copy.signUp.codeLabel}
              hint={copy.signUp.codeHint}
              {...(codeError === undefined ? {} : { error: codeError })}
            >
              {(control) => (
                <Input
                  {...control}
                  ref={codeRef}
                  type="text"
                  name="code"
                  autoComplete="one-time-code"
                  inputMode="numeric"
                  pattern="[0-9]*"
                  maxLength={6}
                  placeholder={copy.signUp.codePlaceholder}
                  value={code}
                  disabled={busy}
                  onChange={(event) => {
                    setCode(event.target.value.replace(/\D/gu, "").slice(0, 6));
                    if (codeError !== undefined) setCodeError(undefined);
                  }}
                />
              )}
            </Field>
          ) : null}

          {failure === null ? null : (
            <Alert
              tone={failure === "rate_limited" ? "warning" : "error"}
              title={
                failure === "conflict"
                  ? copy.signUp.duplicateTitle
                  : failure === "attestation_missing"
                    ? copy.signUp.attestationMissing
                    : failure === "network"
                      ? copy.welcome.offlineTitle
                      : failure === "rate_limited"
                        ? copy.common.rateLimited
                        : copy.signUp.errorTitle
              }
              {...(failure === "conflict"
                ? {
                    action: (
                      <Button variant="outline" onClick={switchMode} disabled={busy}>
                        {copy.signUp.signInInstead}
                      </Button>
                    ),
                  }
                : failure === "attestation_missing"
                  ? {
                      action: (
                        <ButtonLink href={attestationLink} variant="outline">
                          {copy.signUp.attestationAction}
                        </ButtonLink>
                      ),
                    }
                  : {})}
            >
              {failure === "conflict"
                ? copy.signUp.duplicateBody
                : failure === "attestation_missing"
                  ? copy.signUp.attestationMissing
                  : failure === "network"
                    ? copy.common.networkError
                    : failure === "rate_limited"
                      ? copy.common.rateLimited
                      : failure === "unauthenticated"
                        ? copy.common.sessionExpired
                        : failure === "credential"
                          ? copy.signUp.canceledBody
                          : copy.common.serverError}
            </Alert>
          )}

          {online ? null : (
            <Alert tone="info" title={copy.welcome.offlineTitle}>
              {copy.welcome.offlineBody}
            </Alert>
          )}

          <Button
            type="submit"
            isPending={busy}
            disabled={!online || email.trim().length === 0}
            className="w-full tablet:w-auto"
          >
            {primaryLabel}
          </Button>

          <div className="flex flex-col items-start gap-1">
            <Button type="button" variant="ghost" onClick={switchMethod} disabled={busy} className="px-0">
              {method === "passkey" ? copy.signUp.useEmailCode : copy.signUp.usePasskey}
            </Button>
            {method === "code" && stage === "sent" ? (
              <Button
                type="button"
                variant="ghost"
                onClick={() => void sendCode(email.trim())}
                disabled={busy || !online}
                className="px-0"
              >
                {copy.signUp.resendCode}
              </Button>
            ) : null}
            <Button type="button" variant="ghost" onClick={switchMode} disabled={busy} className="px-0">
              {mode === "create" ? copy.signUp.signInInstead : copy.signUp.createInstead}
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}

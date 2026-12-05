"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Alert, Button, TextField } from "../../../components/primitives";

import { ActionLink } from "../action-link";
import { getOnboardingCopy } from "../onboarding-copy";

import {
  beginRegistration,
  beginSignIn,
  completeRegistration,
  completeRegistrationWithCode,
  completeSignIn,
  completeSignInWithCode,
  sendRegistrationCode,
  sendSignInCode,
  type SessionOutcome,
  type SignUpFailureCode,
} from "./actions";
import { createPasskey, getAssertion, passkeysAvailable } from "./webauthn";

export type SignUpMode = "create" | "sign-in";

export interface SignUpFormProps {
  initialMode: SignUpMode;
  next?: string;
  locale?: string;
}

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/u;

function isEmail(value: string): boolean {
  return EMAIL_PATTERN.test(value.trim());
}

function isCancellation(error: unknown): boolean {
  return (
    error instanceof DOMException &&
    (error.name === "NotAllowedError" || error.name === "AbortError")
  );
}

/**
 * Create Account (Screen 3, FEAT-001).
 *
 * The primary action is the passkey path. A browser without passkey support falls into the declared
 * "Code fallback" state automatically, and a duplicate address keeps the entered email while
 * offering the existing sign-in path FEAT-001 requires. Every write is a server action; the browser
 * only produces the WebAuthn credential envelope.
 */
export function SignUpForm({ initialMode, next, locale }: SignUpFormProps) {
  const copy = getOnboardingCopy(locale);
  const router = useRouter();

  const [mode, setMode] = useState<SignUpMode>(initialMode);
  const [email, setEmail] = useState("");
  const [codeMode, setCodeMode] = useState(false);
  const [code, setCode] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [sendingCode, setSendingCode] = useState(false);
  const [failure, setFailure] = useState<SignUpFailureCode | null>(null);
  const [failureStage, setFailureStage] = useState<"send" | "submit" | null>(null);
  const [conflict, setConflict] = useState(false);
  const [passkeyCanceled, setPasskeyCanceled] = useState(false);

  useEffect(() => {
    if (!passkeysAvailable()) setCodeMode(true);
  }, []);

  const validEmail = isEmail(email);
  const canSubmit =
    validEmail && !submitting && (!codeMode || code.trim().length > 0);

  const switchMode = (nextMode: SignUpMode) => {
    setMode(nextMode);
    setCodeMode(!passkeysAvailable());
    setCode(""); 
    setCodeSent(false);
    setFailure(null);
    setConflict(false);
    setPasskeyCanceled(false);
  };

  const finish = (outcome: SessionOutcome) => {
    if (outcome.ok) {
      router.push(outcome.destination);
      router.refresh();
      return;
    }
    if (outcome.code === "conflict") {
      setConflict(true);
      return;
    }
    if (outcome.code === "credential") {
      setPasskeyCanceled(true);
      return;
    }
    setFailure(outcome.code);
  };

  const submitPasskey = async () => {
    setSubmitting(true);
    setFailure(null);
    setFailureStage("submit");
    setConflict(false);
    setPasskeyCanceled(false);
    try {
      if (mode === "create") {
        const challenge = await beginRegistration(email);
        if (!challenge.ok) {
          finish(challenge);
          return;
        }
        const credential = await createPasskey(challenge.publicKey);
        finish(
          await completeRegistration({
            email,
            challengeId: challenge.challengeId,
            credential: { ...credential, response: { ...credential.response } },
          }),
        );
        return;
      }

      const challenge = await beginSignIn(email);
      if (!challenge.ok) {
        finish(challenge);
        return;
      }
      const credential = await getAssertion(challenge.publicKey);
      finish(
        await completeSignIn({
          challengeId: challenge.challengeId,
          credential: { ...credential, response: { ...credential.response } },
          ...(next === undefined ? {} : { next }),
        }),
      );
    } catch (error) {
      if (isCancellation(error)) {
        setPasskeyCanceled(true);
      } else {
        setFailure("server");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const submitCode = async () => {
    setSubmitting(true);
    setFailure(null);
    setFailureStage("submit");
    setConflict(false);
    try {
      if (mode === "create") {
        finish(await completeRegistrationWithCode({ email, code }));
        return;
      }
      finish(
        await completeSignInWithCode({
          email,
          code,
          ...(next === undefined ? {} : { next }),
        }),
      );
    } catch {
      setFailure("server");
    } finally {
      setSubmitting(false);
    }
  };

  const sendCode = async () => {
    setSendingCode(true);
    setFailure(null);
    setFailureStage("send");
    try {
      const outcome =
        mode === "create" ? await sendRegistrationCode(email) : await sendSignInCode(email);
      if (outcome.ok) {
        setCodeSent(true);
      } else {
        setFailure(outcome.code);
      }
    } catch {
      setFailure("server");
    } finally {
      setSendingCode(false);
    }
  };

  const submit = () => {
    if (!canSubmit) return;
    void (codeMode ? submitCode() : submitPasskey());
  };

  const duplicateAction =
    conflict && mode === "create" ? (
      <Button variant="secondary" onClick={() => switchMode("sign-in")}>
        {copy.signUp.signInInstead}
      </Button>
    ) : null;

  const canceledAction = passkeyCanceled ? (
    <Button
      variant="secondary"
      onClick={() => {
        setPasskeyCanceled(false);
        setCodeMode(true);
      }}
    >
      {copy.signUp.useEmailCode}
    </Button>
  ) : null;

  const failureAction =
    failure === null ? null : failure === "attestation_missing" ? (
      <ActionLink href="/age" variant="secondary">
        {copy.signUp.attestationAction}
      </ActionLink>
    ) : (
      <div className="flex flex-wrap items-center gap-3">
        <Button
          variant="secondary"
          onClick={() => {
            void (failureStage === "send" ? sendCode() : submit());
          }}
          loading={failureStage === "send" ? sendingCode : submitting}
          disabled={
            failureStage === "send"
              ? !validEmail || submitting || sendingCode
              : !canSubmit
          }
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
    );

  const failureBody =
    failure === "network"
      ? copy.common.networkError
      : failure === "rate_limited"
        ? copy.common.rateLimited
        : failure === "attestation_missing"
          ? copy.signUp.attestationMissing
          : failure === "code"
            ? copy.signUp.codeInvalid
            : failure === "validation"
              ? copy.signUp.invalidEmail
              : failure === null
                ? ""
                : copy.common.serverError;

  return (
    <div className="mx-auto flex w-full max-w-md flex-col gap-5">
      <div className="flex flex-col gap-3">
        <h1 className="text-balance font-display text-display-2 text-text-primary">
          {mode === "create" ? copy.signUp.title : copy.signUp.signInTitle}
        </h1>
        <p className="text-pretty text-body text-text-secondary">
          {mode === "create" ? copy.signUp.lede : copy.signUp.signInLede}
        </p>
      </div>

      {conflict ? (
        <Alert
          tone="warning"
          title={copy.signUp.duplicateTitle}
          action={duplicateAction}
        >
          {copy.signUp.duplicateBody}
        </Alert>
      ) : null}

      {passkeyCanceled ? (
        <Alert tone="warning" title={copy.signUp.canceledTitle} action={canceledAction}>
          {copy.signUp.canceledBody}
        </Alert>
      ) : null}

      {failure === null ? null : (
        <Alert tone="danger" title={copy.signUp.errorTitle} action={failureAction}>
          {failureBody}
        </Alert>
      )}

      {codeMode && !passkeysAvailable() ? (
        <p className="text-caption text-text-secondary">{copy.signUp.unsupportedNote}</p>
      ) : null}

      <form
        className="flex flex-col gap-4"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <TextField
          label={copy.signUp.emailLabel}
          hint={copy.signUp.emailHint}
          type="email"
          name="email"
          autoComplete="email"
          inputMode="email"
          required
          value={email}
          disabled={submitting}
          onChange={(event) => {
            setEmail(event.target.value);
            setCode("");
            setCodeSent(false);
            setFailure(null);
            setConflict(false);
          }}
          placeholder={copy.signUp.emailPlaceholder}
        />

        {codeMode ? (
          <div className="flex flex-col gap-3">
            <TextField
              label={copy.signUp.codeLabel}
              hint={copy.signUp.codeHint}
              type="text"
              name="code"
              autoComplete="one-time-code"
              inputMode="numeric"
              maxLength={6}
              value={code}
              disabled={submitting}
              onChange={(event) => {
                setCode(event.target.value);
                setFailure(null);
              }}
              placeholder={copy.signUp.codePlaceholder}
            />

            {codeSent ? (
              <Alert tone="info" title={copy.signUp.codeSentTitle}>
                {copy.signUp.codeSentBody(email.trim().toLowerCase())}
              </Alert>
            ) : null}

            <Button
              variant="secondary"
              onClick={() => {
                void sendCode();
              }}
              loading={sendingCode}
              disabled={!validEmail || submitting}
              fullWidth
            >
              {codeSent ? copy.signUp.resendCode : copy.signUp.sendCode}
            </Button>
          </div>
        ) : (
          <p className="text-caption text-text-secondary">{copy.signUp.passkeyNote}</p>
        )}

        <Button type="submit" loading={submitting} disabled={!canSubmit} fullWidth>
          {mode === "create"
            ? codeMode
              ? copy.signUp.createWithCode
              : copy.signUp.createAccount
            : codeMode
              ? copy.signUp.signInWithCode
              : copy.signUp.signIn}
        </Button>
      </form>

      <div className="flex flex-col items-start gap-2 border-t border-border pt-4">
        {codeMode && !passkeysAvailable() ? null : (
          <Button
            variant="ghost"
            onClick={() => {
              setCodeMode((current) => !current);
              setCode("");
              setCodeSent(false);
              setFailure(null);
            }}
            disabled={submitting}
          >
            {codeMode ? copy.signUp.usePasskey : copy.signUp.useEmailCode}
          </Button>
        )}
        <Button
          variant="ghost"
          onClick={() => switchMode(mode === "create" ? "sign-in" : "create")}
          disabled={submitting}
        >
          {mode === "create" ? copy.signUp.signIn : copy.signUp.createInstead}
        </Button>
      </div>
    </div>
  );
}

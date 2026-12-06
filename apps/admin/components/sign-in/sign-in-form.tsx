"use client";

import { useRouter } from "next/navigation";
import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";

import type {
  ChallengeOutcome,
  SessionOutcome,
  SignInFailure,
} from "../../app/actions/sign-in";
import { Alert } from "../ui/alert";
import { Button } from "../ui/button";
import { TextField } from "../ui/field";

export interface SignInFormActions {
  begin: (email: string) => Promise<ChallengeOutcome>;
  verify: (input: {
    challengeId: string;
    code: string;
    next?: string;
  }) => Promise<SessionOutcome>;
  resend: (email: string) => Promise<ChallengeOutcome>;
}

export interface SignInFormProps {
  actions: SignInFormActions;
  nextPath: string;
  expired?: boolean;
}

type Step = "email" | "code";

/** The same copy for an unknown address, a wrong code, and a missing staff role. */
const DENIED_COPY =
  "Access denied. The address and code did not open the console. Check both and try again.";

function identityErrorCopy(failure: SignInFailure): string {
  switch (failure.code) {
    case "denied":
      return DENIED_COPY;
    case "rate_limited":
      return "Too many attempts. Wait a moment, then try again.";
    case "network":
      return "The console could not reach the identity service. Check your connection and try again.";
    case "server":
      return "The identity service is unavailable right now. Try again in a moment.";
    case "validation":
      return "That code was not accepted. Enter the code exactly as it was sent.";
    case "invalid_email":
      return "Enter a valid staff email address.";
  }
}

export function SignInForm({ actions, nextPath, expired = false }: SignInFormProps) {
  const router = useRouter();
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [challengeId, setChallengeId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [failure, setFailure] = useState<SignInFailure | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0);
  const codeRef = useRef<HTMLInputElement>(null);

  const emailError =
    failure?.code === "invalid_email" ? identityErrorCopy(failure) : undefined;

  useEffect(() => {
    if (step === "code") codeRef.current?.focus();
  }, [step]);

  // The server owns the cooldown; this only counts down from the delay it sent.
  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setTimeout(() => {
      setCooldown((remaining) => Math.max(0, remaining - 1));
    }, 1_000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);

  async function requestChallenge(): Promise<void> {
    if (loading || email.trim().length === 0) return;
    setFailure(null);
    setNotice(null);
    setLoading(true);
    let outcome: ChallengeOutcome;
    try {
      outcome = await actions.begin(email);
    } catch {
      outcome = { ok: false, code: "server" };
    }
    setLoading(false);
    if (!outcome.ok) {
      if (outcome.code === "rate_limited" && outcome.retryAfterSeconds !== undefined) {
        setCooldown(outcome.retryAfterSeconds);
      }
      setFailure(outcome);
      return;
    }
    setChallengeId(outcome.challengeId);
    setStep("code");
    setCode("");
    setNotice("Enter the one-time code we sent to your staff address.");
  }

  async function requestSession(): Promise<void> {
    if (loading || challengeId === null || code.trim().length === 0) return;
    setFailure(null);
    setNotice(null);
    setLoading(true);
    let outcome: SessionOutcome;
    try {
      outcome = await actions.verify({ challengeId, code, next: nextPath });
    } catch {
      outcome = { ok: false, code: "server" };
    }
    if (!outcome.ok) {
      setLoading(false);
      setFailure(outcome);
      return;
    }
    // Keep the buttons locked while the session cookie is written and the route
    // transitions; a failed transition leaves the page in its loading state.
    router.push(outcome.destination);
    router.refresh();
  }

  async function requestResend(): Promise<void> {
    if (loading || cooldown > 0) return;
    setFailure(null);
    setNotice(null);
    setLoading(true);
    let outcome: ChallengeOutcome;
    try {
      outcome = await actions.resend(email);
    } catch {
      outcome = { ok: false, code: "server" };
    }
    setLoading(false);
    if (!outcome.ok) {
      if (outcome.code === "rate_limited" && outcome.retryAfterSeconds !== undefined) {
        setCooldown(outcome.retryAfterSeconds);
      }
      setFailure(outcome);
      return;
    }
    setChallengeId(outcome.challengeId);
    setNotice("A fresh code is on its way. Enter the newest code.");
  }

  function onSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (step === "email") {
      void requestChallenge();
    } else {
      void requestSession();
    }
  }

  function retry(): void {
    if (step === "email") {
      void requestChallenge();
    } else {
      void requestSession();
    }
  }

  function tryAnotherCode(): void {
    setFailure(null);
    setCode("");
    codeRef.current?.focus();
  }

  function changeAddress(): void {
    setStep("email");
    setChallengeId(null);
    setCode("");
    setFailure(null);
    setNotice(null);
  }

  return (
    <div className="flex flex-col gap-5">
      <header className="border-b border-border pb-5">
        <p className="font-mono text-caption uppercase tracking-wide text-text-secondary">
          Staff access
        </p>
        <h1 className="mt-2 font-display text-display-2 text-text-primary">
          {step === "email" ? "Staff sign-in" : "Enter your code"}
        </h1>
        <p className="mt-3 text-body text-text-secondary">
          {step === "email"
            ? "Use your staff email address. We will send a one-time code."
            : "The code expires shortly. Enter it to open the console."}
        </p>
      </header>

      {expired ? (
        <Alert tone="warning" title="Session expired" live="polite">
          Sign in again to continue. Nothing was changed.
        </Alert>
      ) : null}

      <form onSubmit={onSubmit} aria-busy={loading} noValidate className="flex flex-col gap-4">
        {step === "email" ? (
          <>
            <TextField
              id="staff-email"
              label="Staff email address"
              type="email"
              inputMode="email"
              autoComplete="username"
              spellCheck={false}
              value={email}
              disabled={loading}
              error={emailError}
              hint="Use the address on your staff account."
              onChange={(event) => {
                setEmail(event.target.value);
                if (failure?.code === "invalid_email") setFailure(null);
              }}
            />
            <Button type="submit" disabled={loading || email.trim().length === 0}>
              {loading ? "Sending code…" : "Continue"}
            </Button>
          </>
        ) : (
          <>
            <p className="text-caption text-text-secondary">
              Code sent to <span className="font-mono text-text-primary">{email}</span>
            </p>
            <TextField
              inputRef={codeRef}
              id="staff-code"
              label="One-time code"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              disabled={loading}
              error={failure?.code === "validation" ? identityErrorCopy(failure) : undefined}
              hint={notice ?? undefined}
              onChange={(event) => {
                setCode(event.target.value);
                if (
                  failure?.code === "denied" ||
                  failure?.code === "validation"
                ) {
                  setFailure(null);
                }
              }}
            />
            <Button type="submit" disabled={loading || code.trim().length === 0}>
              {loading ? "Opening console…" : "Open console"}
            </Button>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Button
                variant="ghost"
                type="button"
                disabled={loading || cooldown > 0}
                onClick={() => void requestResend()}
              >
                {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend code"}
              </Button>
              <Button variant="ghost" type="button" disabled={loading} onClick={changeAddress}>
                Use a different address
              </Button>
            </div>
          </>
        )}

        {failure !== null && failure.code !== "invalid_email" && failure.code !== "validation" ? (
          <Alert
            tone={failure.code === "rate_limited" ? "warning" : "danger"}
            title={failure.code === "denied" ? "Access denied" : "Sign-in failed"}
            live="assertive"
            action={
              <Button
                variant="outline"
                type="button"
                disabled={loading}
                onClick={failure.code === "denied" ? tryAnotherCode : retry}
              >
                {failure.code === "denied" ? "Try another code" : "Try again"}
              </Button>
            }
          >
            {identityErrorCopy(failure)}
          </Alert>
        ) : null}
      </form>

      <p className="text-caption text-text-secondary">
        Every action in the console is audited with your name, role, and reason.
      </p>
    </div>
  );
}

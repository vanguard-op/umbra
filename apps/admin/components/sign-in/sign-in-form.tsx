"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Alert, Button, TextField } from "../ui";

import {
  beginSignIn,
  resendSecondFactor,
  verifySecondFactor,
  type SignInFailure,
} from "../../app/actions/sign-in";

export interface SignInFormProps {
  next?: string;
  /** Set when a case action was discarded because the staff session expired. */
  expired?: boolean;
}

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/u;

function isEmail(value: string): boolean {
  return EMAIL_PATTERN.test(value.trim());
}

function failureCopy(failure: SignInFailure): { title: string; body: string } {
  switch (failure.code) {
    case "denied":
      return {
        title: "Access denied",
        body: "Those details did not open the console. Check the address and code, then try again.",
      };
    case "invalid_email":
      return {
        title: "Check the address",
        body: "Enter the staff email address in the form name@example.com.",
      };
    case "rate_limited":
      return {
        title: "Too many attempts",
        body:
          failure.retryAfterSeconds === undefined
            ? "Wait a moment before trying again."
            : `Wait ${failure.retryAfterSeconds} seconds before trying again.`,
      };
    case "network":
    case "server":
      return {
        title: "The identity service is unavailable",
        body: "The console could not reach sign-in. Check the connection and try again.",
      };
    case "validation":
      return {
        title: "Check the code",
        body: "The code could not be accepted. Request a new code and enter it exactly.",
      };
    default:
      return {
        title: "Sign-in did not complete",
        body: "The console could not verify the details. Try again in a moment.",
      };
  }
}

/**
 * Staff sign-in (Screen 19, NFR-013).
 *
 * One page owns the email step and the second-factor step. The email field is
 * the visual focus; the code and resend action replace it after the address is
 * submitted. The server owns the resend cooldown and returns its remaining
 * seconds on a rate limit; the client never counts its own.
 */
export function SignInForm({ next, expired = false }: SignInFormProps) {
  const router = useRouter();
  const [stage, setStage] = useState<"email" | "code">("email");
  const [email, setEmail] = useState("");
  const [challengeId, setChallengeId] = useState("");
  const [code, setCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [failure, setFailure] = useState<SignInFailure | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const validEmail = isEmail(email);
  const canContinue =
    stage === "email"
      ? validEmail && !submitting
      : challengeId.length > 0 && code.trim().length > 0 && !submitting;

  const startChallenge = async () => {
    setSubmitting(true);
    setFailure(null);
    setNotice(null);
    try {
      const outcome = await beginSignIn(email);
      if (outcome.ok) {
        setChallengeId(outcome.challengeId);
        setStage("code");
        setCode("");
        setNotice(`We sent a one-time code to ${email.trim().toLowerCase()}.`);
      } else {
        setFailure(outcome);
      }
    } catch {
      setFailure({ ok: false, code: "network" });
    } finally {
      setSubmitting(false);
    }
  };

  const verify = async () => {
    setSubmitting(true);
    setFailure(null);
    try {
      const outcome = await verifySecondFactor({
        challengeId,
        code,
        ...(next === undefined ? {} : { next }),
      });
      if (outcome.ok) {
        router.replace(outcome.destination);
        router.refresh();
      } else {
        setFailure(outcome);
      }
    } catch {
      setFailure({ ok: false, code: "network" });
    } finally {
      setSubmitting(false);
    }
  };

  const resend = async () => {
    setResending(true);
    setFailure(null);
    setNotice(null);
    try {
      const outcome = await resendSecondFactor(email);
      if (outcome.ok) {
        setChallengeId(outcome.challengeId);
        setNotice(`A new code is on its way to ${email.trim().toLowerCase()}.`);
      } else {
        setFailure(outcome);
      }
    } catch {
      setFailure({ ok: false, code: "network" });
    } finally {
      setResending(false);
    }
  };

  const submit = () => {
    if (!canContinue) return;
    void (stage === "email" ? startChallenge() : verify());
  };

  const copy = failure === null ? null : failureCopy(failure);

  return (
    <div className="flex flex-col gap-6">
      {expired ? (
        <Alert tone="warning" title="Your session expired">
          The case action was not applied. Sign in again to return to the case.
        </Alert>
      ) : null}

      <form
        className="flex flex-col gap-5"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
        aria-busy={submitting || resending || undefined}
      >
        {stage === "email" ? (
          <TextField
            label="Staff email"
            type="email"
            name="email"
            autoComplete="username"
            inputMode="email"
            placeholder="name@umbra.app"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              setFailure(null);
            }}
            disabled={submitting}
            required
            autoFocus
          />
        ) : (
          <>
            <div className="flex flex-col gap-1">
              <p className="font-body text-caption text-text-secondary">Signing in as</p>
              <p className="font-body text-label font-medium text-text-primary">
                {email.trim().toLowerCase()}
              </p>
            </div>
            <TextField
              label="One-time code"
              name="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              value={code}
              onChange={(event) => {
                setCode(event.target.value);
                setFailure(null);
              }}
              disabled={submitting}
              required
              autoFocus
              hint="Use the code from your staff email."
            />
          </>
        )}

        {notice === null ? null : (
          <p role="status" className="font-body text-caption text-text-secondary">
            {notice}
          </p>
        )}

        {copy === null ? null : (
          <Alert
            tone={failure?.code === "denied" ? "danger" : "warning"}
            title={copy.title}
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  void (stage === "email" ? startChallenge() : verify());
                }}
                loading={submitting}
                disabled={submitting}
              >
                Try again
              </Button>
            }
          >
            {copy.body}
          </Alert>
        )}

        <Button type="submit" fullWidth loading={submitting} disabled={!canContinue}>
          {stage === "email" ? "Continue" : "Verify code"}
        </Button>

        {stage === "code" ? (
          <div className="flex flex-col gap-3 border-t border-border pt-4">
            <p className="font-body text-caption text-text-secondary">
              The code expires shortly. If it has not arrived, request a new one.
            </p>
            <Button
              variant="outline"
              onClick={() => {
                void resend();
              }}
              loading={resending}
              disabled={resending || submitting}
            >
              Send a new code
            </Button>
          </div>
        ) : null}
      </form>
    </div>
  );
}

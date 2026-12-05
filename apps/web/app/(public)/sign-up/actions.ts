"use server";

import type { ApiFailure } from "../../../lib/api/failures";
import { getPublicApi } from "../../../lib/api/server";
import { sessionFromApi, writeSession } from "../../../lib/auth/session";
import { sanitizeReturnPath } from "../../../lib/auth/return-path";

import { clearAttestation, readAttestation } from "../attestation-cookie";

export type SignUpFailureCode =
  | "conflict"
  | "network"
  | "rate_limited"
  | "validation"
  | "credential"
  | "code"
  | "server"
  | "unauthenticated"
  | "attestation_missing"
  | "unknown";

export type SignUpFailure = {
  ok: false;
  code: SignUpFailureCode;
  correlationId?: string;
};

export type ChallengeOutcome =
  | { ok: true; challengeId: string; publicKey: Record<string, unknown>; expiresAt: string }
  | SignUpFailure;

export type SessionOutcome = { ok: true; destination: string } | SignUpFailure;

export type CodeOutcome = { ok: true } | SignUpFailure;

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/u;

function normaliseEmail(value: string): string | null {
  const email = value.trim().toLowerCase();
  return EMAIL_PATTERN.test(email) && email.length >= 3 && email.length <= 320 ? email : null;
}

function mapFailure(failure: ApiFailure, context: "options" | "credentials"): SignUpFailure {
  switch (failure.code) {
    case "conflict":
      return { ok: false, code: "conflict" };
    case "network":
      return { ok: false, code: "network" };
    case "rate_limited":
      return { ok: false, code: "rate_limited" };
    case "validation":
      return { ok: false, code: "validation" };
    case "bad_request":
      return { ok: false, code: context === "credentials" ? "credential" : "validation" };
    case "unauthenticated":
      return { ok: false, code: context === "credentials" ? "credential" : "unauthenticated" };
    case "server_error":
    case "unavailable":
      return { ok: false, code: "server" };
    default:
      return {
        ok: false,
        code: "unknown",
        ...(failure.correlationId === undefined
          ? {}
          : { correlationId: failure.correlationId }),
      };
  }
}

function destinationFrom(next: string | undefined): string {
  return sanitizeReturnPath(next) ?? "/home";
}

function codeFailure(failure: ApiFailure): SignUpFailure {
  if (failure.code === "unauthenticated" || failure.code === "validation") {
    return { ok: false, code: "code" };
  }
  return mapFailure(failure, "credentials");
}

/**
 * Starts passkey account creation (C-001, Screen 3). The age-attestation token is consumed by
 * `completeRegistration`, not here, so the challenge can be created before the browser prompts.
 */
export async function beginRegistration(email: string): Promise<ChallengeOutcome> {
  const address = normaliseEmail(email);
  if (address === null) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("createRegistrationOptions", {
    body: { email: address },
  });
  if (!result.ok) return mapFailure(result.failure, "options");

  return {
    ok: true,
    challengeId: result.data.challengeId,
    publicKey: result.data.publicKey,
    expiresAt: result.data.expiresAt,
  };
}

/**
 * Completes account creation with the passkey the browser produced (FEAT-001, EVT-001–003). The
 * single-use attestation token comes from the HttpOnly cookie set by Screen 2 and is cleared once
 * the session has been written.
 */
export async function completeRegistration(input: {
  email: string;
  challengeId: string;
  credential: Record<string, unknown>;
}): Promise<SessionOutcome> {
  const address = normaliseEmail(input.email);
  if (address === null || input.challengeId.length === 0) {
    return { ok: false, code: "validation" };
  }

  const attestationToken = await readAttestation();
  if (attestationToken === null) return { ok: false, code: "attestation_missing" };

  const result = await getPublicApi().call("registerAccount", {
    body: {
      email: address,
      attestationToken,
      challengeId: input.challengeId,
      credential: input.credential,
    },
  });
  if (!result.ok) {
    if (result.failure.code === "bad_request") {
      // The gateway consumes the single-use attestation before it verifies the credential. A
      // rejected credential therefore leaves no second attempt with this token; send the visitor
      // back to confirm their age rather than trapping them on an error they cannot clear.
      await clearAttestation();
      return { ok: false, code: "attestation_missing" };
    }
    return mapFailure(result.failure, "credentials");
  }

  await writeSession(sessionFromApi(result.data));
  await clearAttestation();
  return { ok: true, destination: "/onboarding/profile" };
}

/** Sends the one-time email code for account creation (FEAT-001, Flow 1 alternate path B). */
export async function sendRegistrationCode(email: string): Promise<CodeOutcome> {
  const address = normaliseEmail(email);
  if (address === null) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("sendEmailCode", {
    body: { email: address, purpose: "registration" },
  });
  if (!result.ok) return mapFailure(result.failure, "options");
  return { ok: true };
}

/** Completes registration with the one-time email code instead of a passkey. */
export async function completeRegistrationWithCode(input: {
  email: string;
  code: string;
}): Promise<SessionOutcome> {
  const address = normaliseEmail(input.email);
  const code = input.code.trim();
  if (address === null || code.length === 0) return { ok: false, code: "validation" };

  const attestationToken = await readAttestation();
  if (attestationToken === null) return { ok: false, code: "attestation_missing" };

  const result = await getPublicApi().call("createEmailCodeSession", {
    body: { email: address, code, attestationToken },
  });
  if (!result.ok) {
    if (result.failure.code === "bad_request") {
      // The code was valid for registration, so a 400 here is the attestation token: it expired
      // or was already spent. Send the visitor back to Screen 2 for a fresh one.
      await clearAttestation();
      return { ok: false, code: "attestation_missing" };
    }
    return codeFailure(result.failure);
  }

  await writeSession(sessionFromApi(result.data));
  await clearAttestation();
  return { ok: true, destination: "/onboarding/profile" };
}

/**
 * Starts passkey sign-in for an existing account (FEAT-001). The challenge deliberately does not
 * reveal whether the address is registered.
 */
export async function beginSignIn(email: string): Promise<ChallengeOutcome> {
  const address = normaliseEmail(email);
  if (address === null) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("createSignInOptions", {
    body: { email: address },
  });
  if (!result.ok) return mapFailure(result.failure, "options");

  return {
    ok: true,
    challengeId: result.data.challengeId,
    publicKey: result.data.publicKey,
    expiresAt: result.data.expiresAt,
  };
}

/** Exchanges a passkey assertion for a session and returns to the requested route. */
export async function completeSignIn(input: {
  challengeId: string;
  credential: Record<string, unknown>;
  next?: string;
}): Promise<SessionOutcome> {
  if (input.challengeId.length === 0) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("createSession", {
    body: { challengeId: input.challengeId, credential: input.credential },
  });
  if (!result.ok) return mapFailure(result.failure, "credentials");

  await writeSession(sessionFromApi(result.data));
  return { ok: true, destination: destinationFrom(input.next) };
}

/** Sends the one-time email code for sign-in. */
export async function sendSignInCode(email: string): Promise<CodeOutcome> {
  const address = normaliseEmail(email);
  if (address === null) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("sendEmailCode", {
    body: { email: address, purpose: "sign_in" },
  });
  if (!result.ok) return mapFailure(result.failure, "options");
  return { ok: true };
}

/** Completes sign-in with the one-time email code. */
export async function completeSignInWithCode(input: {
  email: string;
  code: string;
  next?: string;
}): Promise<SessionOutcome> {
  const address = normaliseEmail(input.email);
  const code = input.code.trim();
  if (address === null || code.length === 0) return { ok: false, code: "validation" };

  const result = await getPublicApi().call("createEmailCodeSession", {
    body: { email: address, code },
  });
  if (!result.ok) return codeFailure(result.failure);

  await writeSession(sessionFromApi(result.data));
  return { ok: true, destination: destinationFrom(input.next) };
}

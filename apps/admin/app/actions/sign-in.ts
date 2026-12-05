"use server";

import { redirect } from "next/navigation";

import {
  createAdminChallenge,
  createAdminSession,
  signOutAdmin,
  type ApiFailure,
} from "../../lib/server/admin-api";
import { sanitizeAdminReturnPath, DEFAULT_ADMIN_PATH } from "../../lib/server/return-path";
import {
  adminSessionFromApi,
  writeAdminSession,
} from "../../lib/server/session";
import { readAdminSession, clearAdminSession } from "../../lib/server/session";

export type SignInFailureCode =
  | "denied"
  | "invalid_email"
  | "validation"
  | "rate_limited"
  | "network"
  | "server";

export interface SignInFailure {
  ok: false;
  code: SignInFailureCode;
  retryAfterSeconds?: number;
}

export type ChallengeOutcome =
  | { ok: true; challengeId: string; expiresAt: string }
  | SignInFailure;

export type SessionOutcome = { ok: true; destination: string } | SignInFailure;

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/u;

function normaliseEmail(value: string): string | null {
  const email = value.trim().toLowerCase();
  return EMAIL_PATTERN.test(email) && email.length >= 3 && email.length <= 320
    ? email
    : null;
}

function mapFailure(failure: ApiFailure): SignInFailure {
  switch (failure.code) {
    case "unauthenticated":
    case "forbidden":
      return { ok: false, code: "denied" };
    case "bad_request":
    case "validation":
      return { ok: false, code: "validation" };
    case "rate_limited":
      return {
        ok: false,
        code: "rate_limited",
        ...(failure.retryAfterSeconds === undefined
          ? {}
          : { retryAfterSeconds: failure.retryAfterSeconds }),
      };
    case "network":
      return { ok: false, code: "network" };
    default:
      return { ok: false, code: "server" };
  }
}

function destinationFrom(next: string | undefined): string {
  return sanitizeAdminReturnPath(next) ?? DEFAULT_ADMIN_PATH;
}

/**
 * Starts staff sign-in and sends the second-factor code (Screen 19, NFR-013).
 * The response never reveals whether the address belongs to a staff account.
 */
export async function beginSignIn(email: string): Promise<ChallengeOutcome> {
  const address = normaliseEmail(email);
  if (address === null) return { ok: false, code: "invalid_email" };

  const result = await createAdminChallenge(address);
  if (!result.ok) return mapFailure(result.failure);
  return {
    ok: true,
    challengeId: result.data.challengeId,
    expiresAt: result.data.expiresAt,
  };
}

/**
 * Verifies the one-time code and writes the staff session. A wrong code, an
 * unknown address, and a missing staff role all return the same denied state.
 */
export async function verifySecondFactor(input: {
  challengeId: string;
  code: string;
  next?: string;
}): Promise<SessionOutcome> {
  if (input.challengeId.length === 0 || input.code.trim().length === 0) {
    return { ok: false, code: "denied" };
  }

  const result = await createAdminSession(input.challengeId, input.code);
  if (!result.ok) return mapFailure(result.failure);

  const session = adminSessionFromApi(result.data);
  if (session === null) return { ok: false, code: "denied" };
  await writeAdminSession(session);
  return { ok: true, destination: destinationFrom(input.next) };
}

/** Issues a fresh challenge and code for the same address; the server owns any cooldown. */
export async function resendSecondFactor(email: string): Promise<ChallengeOutcome> {
  return beginSignIn(email);
}

/** Revokes the staff session and returns to sign-in. */
export async function signOutStaffAction(): Promise<void> {
  const session = await readAdminSession();
  if (session !== null) {
    await signOutAdmin(session.accessToken);
  }
  await clearAdminSession();
  redirect("/admin/sign-in");
}

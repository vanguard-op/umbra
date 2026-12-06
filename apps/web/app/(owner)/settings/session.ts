import { createC001Client, resolveApiBaseUrl, type C001Client } from "../../../lib/api/client";
import type { ApiFailure } from "../../../lib/api/failures";
import { refreshSessionTokens } from "../../../lib/auth/refresh";
import { clearSession, readSession, writeSession } from "../../../lib/auth/session";
import { isAccessTokenExpired, isRefreshTokenExpired } from "../../../lib/auth/session-cookie";

import type { ActionResult } from "./types";

const UNAUTHENTICATED: ApiFailure = { code: "unauthenticated", status: 401 };
const UNREACHABLE: ApiFailure = { code: "network", status: 0 };

export type OwnerClient =
  | { ok: true; client: C001Client }
  | { ok: false; failure: ApiFailure };

/**
 * Builds a C-001 client for one server-action write (NFR-019).
 *
 * A server action arrives after middleware has handed the request through, so an expired access
 * token is rotated here and persisted in the same response; the refresh credential is single-use,
 * so a rotation that is not written would strand the next request. A rejected refresh clears the
 * cookie and returns `unauthenticated` for the caller to route back through sign-in.
 */
export async function ownerClient(): Promise<OwnerClient> {
  let session = await readSession();
  if (session === null || isRefreshTokenExpired(session)) {
    return { ok: false, failure: UNAUTHENTICATED };
  }

  if (isAccessTokenExpired(session)) {
    const outcome = await refreshSessionTokens(session);
    if (outcome.status === "rejected") {
      await clearSession();
      return { ok: false, failure: UNAUTHENTICATED };
    }
    if (outcome.status === "unavailable") {
      return { ok: false, failure: UNREACHABLE };
    }
    session = outcome.session;
    await writeSession(session);
  }

  return {
    ok: true,
    client: createC001Client({
      baseUrl: resolveApiBaseUrl(),
      accessToken: session.accessToken,
    }),
  };
}

/** The failure branch of `ActionResult`; a mapped API failure never succeeds. */
export type ActionFailureResult = Extract<ActionResult, { ok: false }>;

export function actionFailure(failure: ApiFailure): ActionFailureResult {
  return {
    ok: false,
    code: failure.code,
    ...(failure.correlationId === undefined ? {} : { correlationId: failure.correlationId }),
  };
}

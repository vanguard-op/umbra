/**
 * Session and failure plumbing shared by the friend-area server actions (NFR-019).
 *
 * A server action cannot lean on middleware: the request that carries the action may arrive after
 * the access token expired on an already-open screen. The action therefore rotates the single-use
 * refresh credential itself, persists it, and replays the write with the new access token.
 */
import {
  createC001Client,
  resolveApiBaseUrl,
  type C001Client,
} from "../../../lib/api/client";
import type { ApiFailure } from "../../../lib/api/failures";
import { refreshSessionTokens } from "../../../lib/auth/refresh";
import { clearSession, readSession, writeSession } from "../../../lib/auth/session";
import { isAccessTokenExpired, isRefreshTokenExpired } from "../../../lib/auth/session-cookie";

import type { ActionFailureCode } from "./action-types";

export type SessionClientResult =
  | { ok: true; client: C001Client }
  | { ok: false; code: ActionFailureCode };

function clientFor(accessToken: string): C001Client {
  return createC001Client({ baseUrl: resolveApiBaseUrl(), accessToken });
}

/**
 * A client bound to the action caller's session, rotating an expired access token once.
 *
 * `session` means the caller must sign in again; `offline` means the gateway could not answer and
 * the caller should keep the screen's state and retry.
 */
export async function sessionClient(): Promise<SessionClientResult> {
  const session = await readSession();
  if (session === null) return { ok: false, code: "session" };
  if (isRefreshTokenExpired(session)) {
    await clearSession();
    return { ok: false, code: "session" };
  }

  if (!isAccessTokenExpired(session)) {
    return { ok: true, client: clientFor(session.accessToken) };
  }

  const outcome = await refreshSessionTokens(session);
  if (outcome.status === "refreshed") {
    await writeSession(outcome.session);
    return { ok: true, client: clientFor(outcome.session.accessToken) };
  }
  if (outcome.status === "rejected") {
    await clearSession();
    return { ok: false, code: "session" };
  }
  return { ok: false, code: "offline" };
}

/** Maps a typed C-001 failure to the code the screen compositor knows how to render. */
export function actionFailureCode(failure: ApiFailure): ActionFailureCode {
  switch (failure.code) {
    case "network":
      return "offline";
    case "unauthenticated":
      return "session";
    case "forbidden":
      return "forbidden";
    case "conflict":
      return "conflict";
    case "not_found":
      return "expired";
    case "validation":
    case "bad_request":
      return "invalid";
    case "rate_limited":
    case "unavailable":
    case "server_error":
      return "unavailable";
    default:
      return "error";
  }
}

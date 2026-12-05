/**
 * Refresh-credential rotation (NFR-019).
 *
 * Called only when the access token has expired. The refresh token is single-use in C-001, so a
 * caller must persist the returned session immediately; an unpersisted rotation would strand the
 * next request on a revoked credential.
 */
import { createC001Client, resolveApiBaseUrl } from "../api/client";
import { sessionFromApi, type SessionTokens } from "./session-cookie";

export type RefreshOutcome =
  | { status: "refreshed"; session: SessionTokens }
  /** The gateway rejected the credential: expired, revoked, or tied to a withdrawn consent. */
  | { status: "rejected" }
  /** The gateway could not answer. The caller keeps the old session and shows the offline state. */
  | { status: "unavailable" };

export interface RefreshOptions {
  fetch?: typeof globalThis.fetch;
  now?: Date;
}

export async function refreshSessionTokens(
  session: SessionTokens,
  options: RefreshOptions = {},
): Promise<RefreshOutcome> {
  const client = createC001Client({
    baseUrl: resolveApiBaseUrl(),
    ...(options.fetch === undefined ? {} : { fetch: options.fetch }),
  });

  const result = await client.call("refreshSession", {
    body: { refreshToken: session.refreshToken },
  });

  if (result.ok) {
    return { status: "refreshed", session: sessionFromApi(result.data, options.now) };
  }

  if (
    result.failure.code === "unauthenticated" ||
    result.failure.code === "validation" ||
    result.failure.code === "bad_request"
  ) {
    return { status: "rejected" };
  }

  return { status: "unavailable" };
}

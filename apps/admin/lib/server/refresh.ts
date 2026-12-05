/**
 * Staff refresh-credential rotation (C-002; NFR-019).
 *
 * Called only when the access token has expired. The refresh token is
 * single-use, so a caller must persist the returned session immediately; an
 * unpersisted rotation would strand the next request on a revoked credential.
 */
import { refreshAdminSession } from "./admin-api";
import { adminSessionFromApi, type AdminSessionTokens } from "./session-cookie";

export type RefreshOutcome =
  | { status: "refreshed"; session: AdminSessionTokens }
  /** The gateway rejected the credential: expired, revoked, or no longer staff. */
  | { status: "rejected" }
  /** The gateway could not answer. The caller keeps the old session. */
  | { status: "unavailable" };

export interface RefreshOptions {
  fetch?: typeof globalThis.fetch;
  now?: Date;
}

export async function refreshAdminSessionTokens(
  session: AdminSessionTokens,
  options: RefreshOptions = {},
): Promise<RefreshOutcome> {
  const result = await refreshAdminSession(
    session.refreshToken,
    options.fetch,
  );
  if (result.ok) {
    const rotated = adminSessionFromApi(result.data, options.now);
    if (rotated === null) return { status: "rejected" };
    return { status: "refreshed", session: rotated };
  }
  if (
    result.failure.code === "unauthenticated" ||
    result.failure.code === "validation" ||
    result.failure.code === "bad_request" ||
    result.failure.code === "forbidden"
  ) {
    return { status: "rejected" };
  }
  return { status: "unavailable" };
}

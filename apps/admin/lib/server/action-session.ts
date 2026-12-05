/**
 * Session resolution for a server action (C-002; NFR-019).
 *
 * A server action is not covered by the middleware refresh path, so it rotates
 * an expired access token itself and persists the single-use refresh credential
 * before replaying the write. A rejected credential returns null and the action
 * sends the reviewer to sign-in with nothing applied.
 */
import { refreshAdminSessionTokens } from "./refresh";
import { readAdminSession, writeAdminSession } from "./session";
import {
  hasUsableSession,
  isAccessTokenExpired,
  type AdminSessionTokens,
} from "./session-cookie";

export async function sessionForAction(): Promise<AdminSessionTokens | null> {
  const session = await readAdminSession();
  if (session === null || !hasUsableSession(session)) return null;
  if (!isAccessTokenExpired(session)) return session;

  const outcome = await refreshAdminSessionTokens(session);
  if (outcome.status === "refreshed") {
    await writeAdminSession(outcome.session);
    return outcome.session;
  }
  if (outcome.status === "rejected") return null;
  // The gateway could not answer; the write below reports the network failure.
  return session;
}

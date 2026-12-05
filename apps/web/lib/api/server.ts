/**
 * Server wiring for the C-001 client.
 *
 * A server component, server action, or route handler calls `getSessionApi()`; the bearer token comes
 * from the `HttpOnly` cookie and never crosses into a client component. The browser itself never
 * calls the gateway.
 */
import { readSession, type SessionTokens } from "../auth/session";
import { isRefreshTokenExpired } from "../auth/session-cookie";
import { createC001Client, resolveApiBaseUrl, type C001Client } from "./client";

export interface SessionApi {
  client: C001Client;
  session: SessionTokens;
}

/**
 * Returns a client bound to the current session, or null when the owner is signed out or the refresh
 * credential has expired. An access token that has expired is not refreshed here: the rotation must
 * be persisted, so it belongs to the middleware or the server action that owns the write.
 */
export async function getSessionApi(): Promise<SessionApi | null> {
  const session = await readSession();
  if (session === null || isRefreshTokenExpired(session)) return null;
  return {
    client: createC001Client({
      baseUrl: resolveApiBaseUrl(),
      accessToken: session.accessToken,
    }),
    session,
  };
}

/** A public client for the C-001 operations the contract marks `security: []`. */
export function getPublicApi(): C001Client {
  return createC001Client({ baseUrl: resolveApiBaseUrl() });
}

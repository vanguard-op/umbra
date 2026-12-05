/**
 * Server-side session cookie access (NFR-019).
 *
 * Reads, writes, and clears the `HttpOnly` session cookie. Only server components, server actions,
 * and route handlers may import this module; client code receives a projected user, never a token.
 */
import { cookies } from "next/headers";

import {
  SESSION_COOKIE,
  decodeSessionCookie,
  encodeSessionCookie,
  sessionCookieOptions,
  type SessionTokens,
} from "./session-cookie";

export async function readSession(): Promise<SessionTokens | null> {
  const store = await cookies();
  return decodeSessionCookie(store.get(SESSION_COOKIE)?.value);
}

/** Writes the rotated or newly issued session after the gateway has confirmed it. */
export async function writeSession(session: SessionTokens): Promise<void> {
  const store = await cookies();
  store.set(SESSION_COOKIE, encodeSessionCookie(session), sessionCookieOptions(session));
}

export async function clearSession(): Promise<void> {
  const store = await cookies();
  store.delete(SESSION_COOKIE);
}

export {
  ACCESS_TOKEN_LIFETIME_SECONDS,
  REFRESH_TOKEN_LIFETIME_SECONDS,
  SESSION_COOKIE,
  hasUsableSession,
  isAccessTokenExpired,
  isRefreshTokenExpired,
  sessionFromApi,
  type SessionTokens,
} from "./session-cookie";

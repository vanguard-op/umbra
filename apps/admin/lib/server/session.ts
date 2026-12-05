/**
 * Server-side staff session access (NFR-013, NFR-019).
 *
 * Reads, writes, and clears the `HttpOnly` admin session cookie. Only server
 * components, server actions, and route handlers import this module; client
 * code receives a projected identity, never a token.
 */
import { cookies } from "next/headers";

import {
  ADMIN_SESSION_COOKIE,
  decodeAdminSessionCookie,
  encodeAdminSessionCookie,
  sessionCookieOptions,
  type AdminSessionTokens,
} from "./session-cookie";
import { hasUsableSession } from "./session-cookie";

export async function readAdminSession(): Promise<AdminSessionTokens | null> {
  const store = await cookies();
  return decodeAdminSessionCookie(store.get(ADMIN_SESSION_COOKIE)?.value);
}

/** The layout gate: a stored session that has not exhausted its refresh credential. */
export async function readUsableAdminSession(): Promise<AdminSessionTokens | null> {
  const session = await readAdminSession();
  if (session === null || !hasUsableSession(session)) return null;
  return session;
}

export async function writeAdminSession(session: AdminSessionTokens): Promise<void> {
  const store = await cookies();
  store.set(
    ADMIN_SESSION_COOKIE,
    encodeAdminSessionCookie(session),
    sessionCookieOptions(session),
  );
}

export async function clearAdminSession(): Promise<void> {
  const store = await cookies();
  store.delete(ADMIN_SESSION_COOKIE);
}

export {
  ACCESS_TOKEN_LIFETIME_SECONDS,
  ADMIN_SESSION_COOKIE,
  REFRESH_TOKEN_LIFETIME_SECONDS,
  adminSessionFromApi,
  hasUsableSession,
  isAccessTokenExpired,
  isRefreshTokenExpired,
  type AdminSessionTokens,
  type StaffIdentity,
  type StaffRole,
} from "./session-cookie";

/**
 * Session cookie codec and lifetime rules (NFR-019).
 *
 * Pure and edge-safe: middleware, server components, and server actions all decode the same value
 * without importing `next/headers`. The cookie is `HttpOnly` and `Secure` and is written only by
 * server code; tokens never reach client JavaScript or browser storage.
 */
import type { components } from "../api/schema";

export const SESSION_COOKIE = "umbra_session";

/** NFR-019: access token 1,800 seconds, refresh token 30 days. */
export const ACCESS_TOKEN_LIFETIME_SECONDS = 1_800;
export const REFRESH_TOKEN_LIFETIME_SECONDS = 30 * 24 * 60 * 60;

export interface SessionTokens {
  accessToken: string;
  refreshToken: string;
  accessTokenExpiresAt: string;
  refreshTokenExpiresAt: string;
}

export type ApiSession = components["schemas"]["Session"];

function base64UrlEncode(value: string): string {
  const bytes = new TextEncoder().encode(value);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/gu, "-").replace(/\//gu, "_").replace(/=+$/u, "");
}

function base64UrlDecode(value: string): string | null {
  try {
    const padded = value.replace(/-/gu, "+").replace(/_/gu, "/");
    const remainder = padded.length % 4;
    const completed = remainder === 0 ? padded : padded.padEnd(padded.length + (4 - remainder), "=");
    const binary = atob(completed);
    const bytes = new Uint8Array(binary.length);
    for (let index = 0; index < binary.length; index += 1) {
      bytes[index] = binary.charCodeAt(index);
    }
    return new TextDecoder().decode(bytes);
  } catch {
    return null;
  }
}

function addSeconds(now: Date, seconds: number): string {
  return new Date(now.getTime() + seconds * 1_000).toISOString();
}

function isIsoDate(value: string): boolean {
  const time = Date.parse(value);
  return Number.isFinite(time);
}

/** Converts the contract's Session envelope into the cookie's lifetime-bearing record. */
export function sessionFromApi(session: ApiSession, now: Date = new Date()): SessionTokens {
  const accessLifetime =
    Number.isInteger(session.expiresIn) && session.expiresIn > 0
      ? session.expiresIn
      : ACCESS_TOKEN_LIFETIME_SECONDS;
  return {
    accessToken: session.accessToken,
    refreshToken: session.refreshToken,
    accessTokenExpiresAt: addSeconds(now, accessLifetime),
    refreshTokenExpiresAt: addSeconds(now, REFRESH_TOKEN_LIFETIME_SECONDS),
  };
}

export function encodeSessionCookie(session: SessionTokens): string {
  return base64UrlEncode(JSON.stringify(session));
}

/** A malformed, truncated, or foreign cookie decodes to null and is treated as signed out. */
export function decodeSessionCookie(value: string | undefined): SessionTokens | null {
  if (value === undefined || value.length === 0) return null;
  const decoded = base64UrlDecode(value);
  if (decoded === null) return null;
  try {
    const parsed: unknown = JSON.parse(decoded);
    if (typeof parsed !== "object" || parsed === null) return null;
    const record = parsed as Record<string, unknown>;
    const { accessToken, refreshToken, accessTokenExpiresAt, refreshTokenExpiresAt } = record;
    if (
      typeof accessToken !== "string" ||
      accessToken.length === 0 ||
      typeof refreshToken !== "string" ||
      refreshToken.length === 0 ||
      typeof accessTokenExpiresAt !== "string" ||
      !isIsoDate(accessTokenExpiresAt) ||
      typeof refreshTokenExpiresAt !== "string" ||
      !isIsoDate(refreshTokenExpiresAt)
    ) {
      return null;
    }
    return { accessToken, refreshToken, accessTokenExpiresAt, refreshTokenExpiresAt };
  } catch {
    return null;
  }
}

export function isAccessTokenExpired(session: SessionTokens, now: Date = new Date()): boolean {
  return Date.parse(session.accessTokenExpiresAt) <= now.getTime();
}

export function isRefreshTokenExpired(session: SessionTokens, now: Date = new Date()): boolean {
  return Date.parse(session.refreshTokenExpiresAt) <= now.getTime();
}

/** The gate's test: a refresh credential is what keeps a signed-in owner signed in. */
export function hasUsableSession(session: SessionTokens, now: Date = new Date()): boolean {
  return !isRefreshTokenExpired(session, now);
}

/** Remaining seconds until the refresh credential expires, floored at zero for the cookie maxAge. */
export function sessionMaxAgeSeconds(session: SessionTokens, now: Date = new Date()): number {
  const remaining = Math.floor((Date.parse(session.refreshTokenExpiresAt) - now.getTime()) / 1_000);
  return Math.max(0, remaining);
}

export interface SessionCookieOptions {
  httpOnly: true;
  secure: true;
  sameSite: "lax";
  path: "/";
  maxAge: number;
}

export function sessionCookieOptions(
  session: SessionTokens,
  now: Date = new Date(),
): SessionCookieOptions {
  return {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: sessionMaxAgeSeconds(session, now),
  };
}

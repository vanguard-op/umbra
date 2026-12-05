/**
 * Staff session cookie codec and lifetime rules (C-002; NFR-013, NFR-019).
 *
 * Pure and edge-safe: middleware, server components, and server actions decode the
 * same value without importing `next/headers`. The cookie is `HttpOnly` and
 * `Secure`; tokens never reach client JavaScript or browser storage. The role is
 * carried only to draw the console chrome and controls — every read and write is
 * authorised again by the admin API from the bearer token (C-002).
 */
import type { AdminSession } from "./admin-api";

export const ADMIN_SESSION_COOKIE = "umbra_admin_session";

/** NFR-019: access token 1,800 seconds, refresh token 30 days. */
export const ACCESS_TOKEN_LIFETIME_SECONDS = 1_800;
export const REFRESH_TOKEN_LIFETIME_SECONDS = 30 * 24 * 60 * 60;

export type StaffRole = "support" | "trust_safety" | "trust_safety_lead";

export interface StaffIdentity {
  id: string;
  displayName: string;
  role: StaffRole;
}

export interface AdminSessionTokens {
  accessToken: string;
  refreshToken: string;
  accessTokenExpiresAt: string;
  refreshTokenExpiresAt: string;
  user: StaffIdentity;
}

const STAFF_ROLES: ReadonlySet<string> = new Set([
  "support",
  "trust_safety",
  "trust_safety_lead",
]);

export function isStaffRole(value: string): value is StaffRole {
  return STAFF_ROLES.has(value);
}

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
    const completed =
      remainder === 0 ? padded : padded.padEnd(padded.length + (4 - remainder), "=");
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
  return Number.isFinite(Date.parse(value));
}

function readIdentity(value: unknown): StaffIdentity | null {
  if (typeof value !== "object" || value === null) return null;
  const record = value as Record<string, unknown>;
  const { id, displayName, role } = record;
  if (typeof id !== "string" || id.length === 0) return null;
  if (typeof displayName !== "string" || displayName.length === 0) return null;
  if (typeof role !== "string" || !isStaffRole(role)) return null;
  return { id, displayName, role };
}

/**
 * Converts the contract's Session envelope into the cookie's lifetime-bearing
 * record. A non-staff role is rejected: the admin surface never issues an owner
 * session, and a projection that is not staff is treated as signed out.
 */
export function adminSessionFromApi(
  session: AdminSession,
  now: Date = new Date(),
): AdminSessionTokens | null {
  if (!isStaffRole(session.user.role)) return null;
  const accessLifetime =
    Number.isInteger(session.expiresIn) && session.expiresIn > 0
      ? session.expiresIn
      : ACCESS_TOKEN_LIFETIME_SECONDS;
  return {
    accessToken: session.accessToken,
    refreshToken: session.refreshToken,
    accessTokenExpiresAt: addSeconds(now, accessLifetime),
    refreshTokenExpiresAt: addSeconds(now, REFRESH_TOKEN_LIFETIME_SECONDS),
    user: {
      id: session.user.id,
      displayName: session.user.displayName,
      role: session.user.role,
    },
  };
}

export function encodeAdminSessionCookie(session: AdminSessionTokens): string {
  return base64UrlEncode(JSON.stringify(session));
}

/** A malformed, truncated, or foreign cookie decodes to null and is treated as signed out. */
export function decodeAdminSessionCookie(
  value: string | undefined,
): AdminSessionTokens | null {
  if (value === undefined || value.length === 0) return null;
  const decoded = base64UrlDecode(value);
  if (decoded === null) return null;
  try {
    const parsed: unknown = JSON.parse(decoded);
    if (typeof parsed !== "object" || parsed === null) return null;
    const record = parsed as Record<string, unknown>;
    const {
      accessToken,
      refreshToken,
      accessTokenExpiresAt,
      refreshTokenExpiresAt,
    } = record;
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
    const user = readIdentity(record.user);
    if (user === null) return null;
    return {
      accessToken,
      refreshToken,
      accessTokenExpiresAt,
      refreshTokenExpiresAt,
      user,
    };
  } catch {
    return null;
  }
}

export function isAccessTokenExpired(
  session: AdminSessionTokens,
  now: Date = new Date(),
): boolean {
  return Date.parse(session.accessTokenExpiresAt) <= now.getTime();
}

export function isRefreshTokenExpired(
  session: AdminSessionTokens,
  now: Date = new Date(),
): boolean {
  return Date.parse(session.refreshTokenExpiresAt) <= now.getTime();
}

/** A staff member stays signed in while the refresh credential is valid. */
export function hasUsableSession(
  session: AdminSessionTokens,
  now: Date = new Date(),
): boolean {
  return !isRefreshTokenExpired(session, now);
}

export function sessionMaxAgeSeconds(
  session: AdminSessionTokens,
  now: Date = new Date(),
): number {
  const remaining = Math.floor(
    (Date.parse(session.refreshTokenExpiresAt) - now.getTime()) / 1_000,
  );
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
  session: AdminSessionTokens,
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

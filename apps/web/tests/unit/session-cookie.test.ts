// @vitest-environment node
import { describe, expect, it } from "vitest";

import {
  ACCESS_TOKEN_LIFETIME_SECONDS,
  REFRESH_TOKEN_LIFETIME_SECONDS,
  decodeSessionCookie,
  encodeSessionCookie,
  hasUsableSession,
  isAccessTokenExpired,
  isRefreshTokenExpired,
  sessionCookieOptions,
  sessionFromApi,
  sessionMaxAgeSeconds,
  type SessionTokens,
} from "../../lib/auth/session-cookie";

const NOW = new Date("2026-01-01T00:00:00.000Z");

function tokens(overrides: Partial<SessionTokens> = {}): SessionTokens {
  return {
    accessToken: "access-token",
    refreshToken: "refresh-token",
    accessTokenExpiresAt: "2026-01-01T00:30:00.000Z",
    refreshTokenExpiresAt: "2026-01-31T00:00:00.000Z",
    ...overrides,
  };
}

describe("session cookie codec", () => {
  it("round-trips a session without exposing a readable token value", () => {
    const encoded = encodeSessionCookie(tokens());

    expect(encoded).not.toContain("access-token");
    expect(encoded).not.toContain("refresh-token");
    expect(decodeSessionCookie(encoded)).toEqual(tokens());
  });

  it("treats a malformed or truncated value as signed out", () => {
    expect(decodeSessionCookie(undefined)).toBeNull();
    expect(decodeSessionCookie("")).toBeNull();
    expect(decodeSessionCookie("not-base64-json")).toBeNull();
    expect(decodeSessionCookie(encodeSessionCookie(tokens()).slice(0, 10))).toBeNull();
  });

  it("rejects a decoded object missing a token or a lifetime", () => {
    const missingRefresh = Buffer.from(
      JSON.stringify({
        accessToken: "a",
        accessTokenExpiresAt: "2026-01-01T00:30:00.000Z",
        refreshTokenExpiresAt: "2026-01-31T00:00:00.000Z",
      }),
    )
      .toString("base64url")
      .replace(/=+$/u, "");

    expect(decodeSessionCookie(missingRefresh)).toBeNull();
  });

  it("derives the access lifetime from the contract's expiresIn", () => {
    const session = sessionFromApi(
      {
        accessToken: "a",
        refreshToken: "r",
        tokenType: "Bearer",
        expiresIn: ACCESS_TOKEN_LIFETIME_SECONDS,
        user: {
          id: "user-1",
          displayName: "Dana",
          email: "dana@example.com",
          locale: "en-US",
          timeZone: "Etc/UTC",
          role: "user",
          status: "active",
          createdAt: "2025-12-01T00:00:00.000Z",
        },
      },
      NOW,
    );

    expect(session.accessTokenExpiresAt).toBe("2026-01-01T00:30:00.000Z");
    expect(session.refreshTokenExpiresAt).toBe("2026-01-31T00:00:00.000Z");
    expect(REFRESH_TOKEN_LIFETIME_SECONDS).toBe(60 * 60 * 24 * 30);
  });

  it("evaluates access and refresh expiry independently", () => {
    const session = tokens();

    expect(isAccessTokenExpired(session, NOW)).toBe(false);
    expect(isAccessTokenExpired(session, new Date("2026-01-01T00:30:00.000Z"))).toBe(true);
    expect(isRefreshTokenExpired(session, NOW)).toBe(false);
    expect(hasUsableSession(session, new Date("2026-01-15T00:00:00.000Z"))).toBe(true);
    expect(hasUsableSession(session, new Date("2026-02-01T00:00:00.000Z"))).toBe(false);
  });

  it("sets HttpOnly, Secure, and a maxAge bounded by the refresh lifetime", () => {
    const options = sessionCookieOptions(tokens(), NOW);

    expect(options.httpOnly).toBe(true);
    expect(options.secure).toBe(true);
    expect(options.sameSite).toBe("lax");
    expect(options.path).toBe("/");
    expect(options.maxAge).toBe(sessionMaxAgeSeconds(tokens(), NOW));
    expect(options.maxAge).toBe(REFRESH_TOKEN_LIFETIME_SECONDS);
  });

  it("floors the remaining lifetime at zero rather than writing a negative maxAge", () => {
    expect(sessionMaxAgeSeconds(tokens(), new Date("2026-03-01T00:00:00.000Z"))).toBe(0);
  });
});

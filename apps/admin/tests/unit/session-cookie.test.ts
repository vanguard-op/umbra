import { describe, expect, it } from "vitest";

import {
  adminSessionFromApi,
  decodeAdminSessionCookie,
  encodeAdminSessionCookie,
  hasUsableSession,
  isAccessTokenExpired,
  sessionMaxAgeSeconds,
  type AdminSessionTokens,
} from "../../lib/server/session-cookie";
import type { AdminSession } from "../../lib/server/admin-api";

const API_SESSION: AdminSession = {
  accessToken: "access-token",
  refreshToken: "refresh-token",
  tokenType: "Bearer",
  expiresIn: 1_800,
  user: { id: "staff-1", displayName: "Rae Molina", role: "trust_safety" },
};

describe("staff session cookie (C-002; NFR-013, NFR-019)", () => {
  it("converts the Session envelope and keeps the staff role", () => {
    const now = new Date("2026-12-05T12:00:00.000Z");
    const session = adminSessionFromApi(API_SESSION, now);
    expect(session).not.toBeNull();
    expect(session?.user).toEqual({
      id: "staff-1",
      displayName: "Rae Molina",
      role: "trust_safety",
    });
    expect(session?.accessTokenExpiresAt).toBe("2026-12-05T12:30:00.000Z");
    expect(session?.refreshTokenExpiresAt).toBe("2027-01-04T12:00:00.000Z");
  });

  it("rejects an owner session on the staff surface", () => {
    expect(
      adminSessionFromApi({
        ...API_SESSION,
        user: { ...API_SESSION.user, role: "user" },
      }),
    ).toBeNull();
  });

  it("round-trips the cookie and rejects a malformed value", () => {
    const session = adminSessionFromApi(API_SESSION);
    if (session === null) throw new Error("expected a staff session");
    expect(decodeAdminSessionCookie(encodeAdminSessionCookie(session))).toEqual(session);
    expect(decodeAdminSessionCookie(undefined)).toBeNull();
    expect(decodeAdminSessionCookie("not-a-cookie")).toBeNull();
    expect(decodeAdminSessionCookie(btoa(JSON.stringify({ accessToken: "x" })))).toBeNull();
  });

  it("expires the access token before the refresh credential", () => {
    const session = adminSessionFromApi(
      API_SESSION,
      new Date("2026-12-05T12:00:00.000Z"),
    ) as AdminSessionTokens;
    expect(isAccessTokenExpired(session, new Date("2026-12-05T12:29:00.000Z"))).toBe(false);
    expect(isAccessTokenExpired(session, new Date("2026-12-05T12:31:00.000Z"))).toBe(true);
    expect(hasUsableSession(session, new Date("2026-12-31T00:00:00.000Z"))).toBe(true);
    expect(hasUsableSession(session, new Date("2027-01-05T00:00:00.000Z"))).toBe(false);
    expect(sessionMaxAgeSeconds(session, new Date("2026-12-05T12:00:00.000Z"))).toBe(
      30 * 24 * 60 * 60,
    );
  });
});

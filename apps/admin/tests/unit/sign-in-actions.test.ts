import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  beginSignIn,
  resendSecondFactor,
  signOutStaffAction,
  verifySecondFactor,
} from "../../app/actions/sign-in";

const mocks = vi.hoisted(() => ({
  createChallenge: vi.fn(),
  createSession: vi.fn(),
  signOutApi: vi.fn(),
  writeSession: vi.fn(),
  readSession: vi.fn(),
  clearSession: vi.fn(),
  adminSessionFromApi: vi.fn(),
  redirect: vi.fn(),
}));

vi.mock("../../lib/server/admin-api", () => ({
  createAdminChallenge: mocks.createChallenge,
  createAdminSession: mocks.createSession,
  signOutAdmin: mocks.signOutApi,
}));

vi.mock("../../lib/server/session", () => ({
  writeAdminSession: mocks.writeSession,
  readAdminSession: mocks.readSession,
  clearAdminSession: mocks.clearSession,
  adminSessionFromApi: mocks.adminSessionFromApi,
}));

vi.mock("next/navigation", () => ({ redirect: mocks.redirect }));

const STAFF_SESSION = {
  accessToken: "access",
  refreshToken: "refresh",
  accessTokenExpiresAt: "2026-12-05T12:30:00.000Z",
  refreshTokenExpiresAt: "2027-01-04T12:00:00.000Z",
  user: { id: "staff-1", displayName: "Rae", role: "trust_safety" },
};

describe("staff sign-in actions (C-002; Screen 19, NFR-013)", () => {
  beforeEach(() => {
    for (const mock of Object.values(mocks)) mock.mockReset();
    mocks.writeSession.mockResolvedValue(undefined);
    mocks.clearSession.mockResolvedValue(undefined);
  });

  it("refuses an invalid address before calling the identity service", async () => {
    expect(await beginSignIn("not-an-address")).toEqual({
      ok: false,
      code: "invalid_email",
    });
    expect(mocks.createChallenge).not.toHaveBeenCalled();
  });

  it("normalises the address and returns the challenge", async () => {
    mocks.createChallenge.mockResolvedValue({
      ok: true,
      data: { challengeId: "challenge-1", expiresAt: "2026-12-05T12:05:00.000Z" },
    });

    const outcome = await beginSignIn("  Rae@Umbra.App ");

    expect(mocks.createChallenge).toHaveBeenCalledWith("rae@umbra.app");
    expect(outcome).toEqual({
      ok: true,
      challengeId: "challenge-1",
      expiresAt: "2026-12-05T12:05:00.000Z",
    });
  });

  it("returns one denied state for a wrong code and writes no session", async () => {
    mocks.createSession.mockResolvedValue({
      ok: false,
      failure: { code: "unauthenticated", status: 401 },
    });

    const outcome = await verifySecondFactor({ challengeId: "c1", code: "000000" });

    expect(outcome).toEqual({ ok: false, code: "denied" });
    expect(mocks.writeSession).not.toHaveBeenCalled();
  });

  it("returns one denied state when the session projection is not staff", async () => {
    mocks.createSession.mockResolvedValue({
      ok: true,
      data: {
        accessToken: "a",
        refreshToken: "r",
        tokenType: "Bearer",
        expiresIn: 1800,
        user: { id: "u", displayName: "Owner", role: "user" },
      },
    });
    mocks.adminSessionFromApi.mockReturnValue(null);

    expect(await verifySecondFactor({ challengeId: "c1", code: "123456" })).toEqual({
      ok: false,
      code: "denied",
    });
    expect(mocks.writeSession).not.toHaveBeenCalled();
  });

  it("writes the staff session and sanitises an external return path", async () => {
    mocks.createSession.mockResolvedValue({
      ok: true,
      data: {
        accessToken: "a",
        refreshToken: "r",
        tokenType: "Bearer",
        expiresIn: 1800,
        user: { id: "u", displayName: "Rae", role: "trust_safety" },
      },
    });
    mocks.adminSessionFromApi.mockReturnValue(STAFF_SESSION);

    const outcome = await verifySecondFactor({
      challengeId: "c1",
      code: "123456",
      next: "https://evil.example",
    });

    expect(mocks.writeSession).toHaveBeenCalledWith(STAFF_SESSION);
    expect(outcome).toEqual({ ok: true, destination: "/admin" });
  });

  it("returns to the requested case and reports a rate limit with the server delay", async () => {
    mocks.createSession.mockResolvedValue({
      ok: true,
      data: {
        accessToken: "a",
        refreshToken: "r",
        tokenType: "Bearer",
        expiresIn: 1800,
        user: { id: "u", displayName: "Rae", role: "trust_safety" },
      },
    });
    mocks.adminSessionFromApi.mockReturnValue(STAFF_SESSION);

    expect(
      await verifySecondFactor({
        challengeId: "c1",
        code: "123456",
        next: "/admin/reports/case-1",
      }),
    ).toEqual({ ok: true, destination: "/admin/reports/case-1" });

    mocks.createChallenge.mockResolvedValue({
      ok: false,
      failure: { code: "rate_limited", status: 429, retryAfterSeconds: 42 },
    });
    expect(await resendSecondFactor("rae@umbra.app")).toEqual({
      ok: false,
      code: "rate_limited",
      retryAfterSeconds: 42,
    });
  });

  it("clears the cookie and returns to sign-in on sign-out", async () => {
    mocks.readSession.mockResolvedValue(STAFF_SESSION);
    mocks.signOutApi.mockResolvedValue({ ok: true, data: undefined });

    await signOutStaffAction();

    expect(mocks.signOutApi).toHaveBeenCalledWith("access");
    expect(mocks.clearSession).toHaveBeenCalled();
    expect(mocks.redirect).toHaveBeenCalledWith("/admin/sign-in");
  });
});

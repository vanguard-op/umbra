import { beforeEach, describe, expect, it, vi } from "vitest";

import type { SessionTokens } from "../../lib/auth/session-cookie";

const session = vi.hoisted(() => ({
  readSession: vi.fn(),
  writeSession: vi.fn(),
  clearSession: vi.fn(),
}));

const refresh = vi.hoisted(() => ({
  refreshSessionTokens: vi.fn(),
}));

const gateway = vi.hoisted(() => ({
  call: vi.fn(),
  createC001Client: vi.fn(),
}));

vi.mock("../../lib/auth/session", () => session);
vi.mock("../../lib/auth/refresh", () => refresh);
vi.mock("../../lib/api/client", () => ({
  createC001Client: gateway.createC001Client,
  resolveApiBaseUrl: () => "http://gateway.test",
}));

import { actionFailureCode, sessionClient } from "../../app/(owner)/friends/action-support";

const SESSION: SessionTokens = {
  accessToken: "access-token",
  refreshToken: "refresh-token",
  accessTokenExpiresAt: "2030-01-01T00:00:00.000Z",
  refreshTokenExpiresAt: "2030-01-01T00:00:00.000Z",
};

const ROTATED: SessionTokens = {
  accessToken: "rotated-access",
  refreshToken: "rotated-refresh",
  accessTokenExpiresAt: "2030-01-02T00:00:00.000Z",
  refreshTokenExpiresAt: "2030-01-02T00:00:00.000Z",
};

beforeEach(() => {
  session.readSession.mockReset();
  session.writeSession.mockReset();
  session.clearSession.mockReset();
  refresh.refreshSessionTokens.mockReset();
  gateway.createC001Client.mockReset();
  gateway.createC001Client.mockImplementation(() => ({
    baseUrl: "http://gateway.test",
    call: gateway.call,
  }));
});

describe("sessionClient", () => {
  it("reports a signed-out caller without creating a client", async () => {
    session.readSession.mockResolvedValue(null);

    await expect(sessionClient()).resolves.toEqual({ ok: false, code: "session" });
    expect(gateway.createC001Client).not.toHaveBeenCalled();
  });

  it("clears a session whose refresh credential has expired", async () => {
    session.readSession.mockResolvedValue({
      ...SESSION,
      refreshTokenExpiresAt: "2020-01-01T00:00:00.000Z",
    });

    await expect(sessionClient()).resolves.toEqual({ ok: false, code: "session" });
    expect(session.clearSession).toHaveBeenCalledTimes(1);
  });

  it("binds an unexpired access token without rotating it", async () => {
    session.readSession.mockResolvedValue(SESSION);

    await expect(sessionClient()).resolves.toMatchObject({ ok: true });
    expect(gateway.createC001Client).toHaveBeenCalledWith({
      baseUrl: "http://gateway.test",
      accessToken: "access-token",
    });
    expect(refresh.refreshSessionTokens).not.toHaveBeenCalled();
  });

  it("rotates an expired access token and persists the new session (NFR-019)", async () => {
    session.readSession.mockResolvedValue({
      ...SESSION,
      accessTokenExpiresAt: "2020-01-01T00:00:00.000Z",
    });
    refresh.refreshSessionTokens.mockResolvedValue({ status: "refreshed", session: ROTATED });

    await expect(sessionClient()).resolves.toMatchObject({ ok: true });
    expect(session.writeSession).toHaveBeenCalledWith(ROTATED);
    expect(gateway.createC001Client).toHaveBeenCalledWith({
      baseUrl: "http://gateway.test",
      accessToken: "rotated-access",
    });
  });

  it("clears the session when the gateway rejects the refresh credential", async () => {
    session.readSession.mockResolvedValue({
      ...SESSION,
      accessTokenExpiresAt: "2020-01-01T00:00:00.000Z",
    });
    refresh.refreshSessionTokens.mockResolvedValue({ status: "rejected" });

    await expect(sessionClient()).resolves.toEqual({ ok: false, code: "session" });
    expect(session.clearSession).toHaveBeenCalledTimes(1);
  });

  it("keeps the caller offline when the gateway cannot rotate", async () => {
    session.readSession.mockResolvedValue({
      ...SESSION,
      accessTokenExpiresAt: "2020-01-01T00:00:00.000Z",
    });
    refresh.refreshSessionTokens.mockResolvedValue({ status: "unavailable" });

    await expect(sessionClient()).resolves.toEqual({ ok: false, code: "offline" });
  });
});

describe("actionFailureCode", () => {
  it.each([
    ["network", "offline"],
    ["unauthenticated", "session"],
    ["forbidden", "forbidden"],
    ["conflict", "conflict"],
    ["not_found", "expired"],
    ["validation", "invalid"],
    ["bad_request", "invalid"],
    ["rate_limited", "unavailable"],
    ["server_error", "unavailable"],
    ["unexpected", "error"],
  ] as const)("maps %s to %s", (code, expected) => {
    expect(actionFailureCode({ code, status: 0 })).toBe(expected);
  });
});

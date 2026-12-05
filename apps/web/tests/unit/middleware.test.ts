// @vitest-environment node
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { middleware } from "../../middleware";
import {
  SESSION_COOKIE,
  encodeSessionCookie,
  sessionFromApi,
  type SessionTokens,
} from "../../lib/auth/session-cookie";

const USER = {
  id: "user-1",
  displayName: "Dana",
  email: "dana@example.com",
  locale: "en-US" as const,
  timeZone: "Etc/UTC",
  role: "user" as const,
  status: "active" as const,
  createdAt: "2025-12-01T00:00:00.000Z",
};

function activeSession(now = new Date()): SessionTokens {
  return sessionFromApi(
    {
      accessToken: "access-token",
      refreshToken: "refresh-token",
      tokenType: "Bearer",
      expiresIn: 1_800,
      user: USER,
    },
    now,
  );
}

function request(path: string, session?: SessionTokens): NextRequest {
  const headers: Record<string, string> = {};
  if (session !== undefined) {
    headers.cookie = `${SESSION_COOKIE}=${encodeSessionCookie(session)}`;
  }
  return new NextRequest(`https://app.test${path}`, { headers });
}

function refreshBody(): string {
  return JSON.stringify({
    accessToken: "rotated-access",
    refreshToken: "rotated-refresh",
    tokenType: "Bearer",
    expiresIn: 1_800,
    user: USER,
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("signed-out gate", () => {
  it("sends a signed-out deep link to Welcome with the requested route", async () => {
    const response = await middleware(request("/home?tab=approvals"));

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe(
      "https://app.test/welcome?next=%2Fhome%3Ftab%3Dapprovals",
    );
  });

  it("leaves a signed-out public route alone", async () => {
    const response = await middleware(request("/welcome"));

    expect(response.headers.get("x-middleware-next")).toBe("1");
  });

  it("leaves the invite consent route public", async () => {
    const response = await middleware(request("/invite/token-1"));

    expect(response.headers.get("x-middleware-next")).toBe("1");
  });

  it("treats a malformed cookie as signed out and clears it", async () => {
    const nextRequest = new NextRequest("https://app.test/settings", {
      headers: { cookie: `${SESSION_COOKIE}=broken` },
    });

    const response = await middleware(nextRequest);

    expect(response.headers.get("location")).toBe(
      "https://app.test/welcome?next=%2Fsettings",
    );
    expect(response.headers.get("set-cookie")).toContain("umbra_session=;");
  });

  it("redirects a signed-in owner away from Welcome to the requested route", async () => {
    const response = await middleware(request("/welcome?next=%2Fthreads%2Fthread-1", activeSession()));

    expect(response.headers.get("location")).toBe("https://app.test/threads/thread-1");
  });

  it("refuses an external next target and falls back to Home", async () => {
    const response = await middleware(
      request("/welcome?next=https%3A%2F%2Fevil.example", activeSession()),
    );

    expect(response.headers.get("location")).toBe("https://app.test/home");
  });

  it("lets a signed-in account reach Age Attestation so the page can check its status", async () => {
    const response = await middleware(request("/age", activeSession()));

    expect(response.headers.get("x-middleware-next")).toBe("1");
    expect(response.headers.get("location")).toBeNull();
  });
});

describe("expired access token", () => {
  it("rotates the session and replays the request with the new cookie", async () => {
    const expired = sessionFromApi(
      {
        accessToken: "old-access",
        refreshToken: "old-refresh",
        tokenType: "Bearer",
        expiresIn: 1,
        user: USER,
      },
      new Date(Date.now() - 60_000),
    );
    const fetchMock = vi.fn(async () =>
      new Response(refreshBody(), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const response = await middleware(request("/friends", expired));

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("https://app.test/friends");
    const setCookie = response.headers.get("set-cookie") ?? "";
    expect(setCookie).toContain(`${SESSION_COOKIE}=`);
    expect(setCookie).toContain("HttpOnly");
    expect(setCookie).toContain("Secure");
  });

  it("clears a rejected refresh credential and returns to Welcome", async () => {
    const expired = sessionFromApi(
      {
        accessToken: "old-access",
        refreshToken: "revoked-refresh",
        tokenType: "Bearer",
        expiresIn: 1,
        user: USER,
      },
      new Date(Date.now() - 60_000),
    );
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            type: "https://umbra.app/problems/unauthorized",
            title: "Unauthorized",
            status: 401,
            detail: "The refresh token is invalid.",
            correlationId: "corr-1",
          }),
          { status: 401, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );

    const response = await middleware(request("/threads", expired));

    expect(response.headers.get("location")).toBe(
      "https://app.test/welcome?next=%2Fthreads",
    );
    expect(response.headers.get("set-cookie")).toContain("umbra_session=;");
  });

  it("does not sign the owner out when the gateway is unreachable", async () => {
    const expired = sessionFromApi(
      {
        accessToken: "old-access",
        refreshToken: "refresh-token",
        tokenType: "Bearer",
        expiresIn: 1,
        user: USER,
      },
      new Date(Date.now() - 60_000),
    );
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("fetch failed");
      }),
    );

    const response = await middleware(request("/threads", expired));

    expect(response.headers.get("x-middleware-next")).toBe("1");
  });

  it("does not call the gateway while the access token is valid", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    const response = await middleware(request("/home", activeSession()));

    expect(fetchMock).not.toHaveBeenCalled();
    expect(response.headers.get("x-middleware-next")).toBe("1");
  });
});

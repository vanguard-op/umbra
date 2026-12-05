// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";

import { createC001Client } from "../../lib/api/client";
import type { components } from "../../lib/api/schema";

interface Captured {
  url: URL;
  init: RequestInit;
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function problemResponse(status: number, extraHeaders: Record<string, string> = {}): Response {
  return new Response(
    JSON.stringify({
      type: "https://umbra.app/problems/validation",
      title: "Unprocessable",
      status,
      detail: "A field failed validation.",
      correlationId: "corr-123",
    }),
    {
      status,
      headers: { "Content-Type": "application/problem+json", ...extraHeaders },
    },
  );
}

function client(fetchImpl: typeof globalThis.fetch) {
  return createC001Client({
    baseUrl: "https://api.test/",
    accessToken: "access-token",
    fetch: fetchImpl,
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("C-001 client", () => {
  it("sends the bearer token and reads a typed body", async () => {
    const calls: Captured[] = [];
    const fetchImpl = vi.fn(async (url: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: new URL(String(url)), init: init ?? {} });
      return jsonResponse({ id: "user-1", displayName: "Dana" });
    }) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("getCurrentUser");

    expect(result.ok).toBe(true);
    if (result.ok) expect(result.data.displayName).toBe("Dana");
    expect(calls).toHaveLength(1);
    expect(calls[0]?.url.toString()).toBe("https://api.test/v1/users/me");
    expect(new Headers(calls[0]?.init.headers).get("Authorization")).toBe("Bearer access-token");
    expect(calls[0]?.init.cache).toBe("no-store");
  });

  it("fills path parameters and encodes query values", async () => {
    const calls: Captured[] = [];
    const fetchImpl = vi.fn(async (url: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: new URL(String(url)), init: init ?? {} });
      return jsonResponse({ items: [], nextCursor: null });
    }) as unknown as typeof globalThis.fetch;

    await client(fetchImpl).call("listMessages", {
      path: { threadId: "a/b" },
      query: { limit: 10, cursor: "next token" },
    });

    const url = calls[0]?.url;
    expect(url?.pathname).toBe("/v1/threads/a%2Fb/messages");
    expect(url?.searchParams.get("limit")).toBe("10");
    expect(url?.searchParams.get("cursor")).toBe("next token");
  });

  it("serialises a JSON body and the idempotency header", async () => {
    const calls: Captured[] = [];
    const fetchImpl = vi.fn(async (url: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: new URL(String(url)), init: init ?? {} });
      return jsonResponse({ id: "message-1" }, 201);
    }) as unknown as typeof globalThis.fetch;

    await client(fetchImpl).call("createMessage", {
      path: { threadId: "thread-1" },
      body: { body: "Hello" },
      idempotencyKey: "key-1",
    });

    const init = calls[0]?.init;
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe(JSON.stringify({ body: "Hello" }));
    const headers = new Headers(init?.headers);
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.get("Idempotency-Key")).toBe("key-1");
  });

  it("accepts a typed body for an operation whose request body is optional", async () => {
    const calls: Captured[] = [];
    const fetchImpl = vi.fn(async (url: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: new URL(String(url)), init: init ?? {} });
      return jsonResponse({ invite: { id: "invite-1" }, token: "one-time" }, 201);
    }) as unknown as typeof globalThis.fetch;

    const body: components["schemas"]["CreateInviteRequest"] = {
      invitedEmail: "friend@example.com",
    };
    await client(fetchImpl).call("createInvite", { body });

    const init = calls[0]?.init;
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe(JSON.stringify(body));
    expect(new Headers(init?.headers).get("Content-Type")).toBe("application/json");
  });

  it("omits the body when an optional request body is not supplied", async () => {
    const calls: Captured[] = [];
    const fetchImpl = vi.fn(async (url: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: new URL(String(url)), init: init ?? {} });
      return jsonResponse({ invite: { id: "invite-1" }, token: "one-time" }, 201);
    }) as unknown as typeof globalThis.fetch;

    await client(fetchImpl).call("createInvite");

    expect(calls[0]?.init.body).toBeUndefined();
    expect(new Headers(calls[0]?.init.headers).get("Content-Type")).toBeNull();
  });

  it("maps an RFC 9457 problem to a typed failure", async () => {
    const fetchImpl = vi.fn(async () => problemResponse(422)) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("updateCurrentUser", {
      body: { displayName: "Dana" },
    });

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.failure.code).toBe("validation");
      expect(result.failure.status).toBe(422);
      expect(result.failure.correlationId).toBe("corr-123");
      expect(result.failure.problem?.detail).toBe("A field failed validation.");
    }
  });

  it("carries Retry-After on a rate-limited failure", async () => {
    const fetchImpl = vi.fn(async () =>
      problemResponse(429, { "Retry-After": "12" }),
    ) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("getCurrentUser");

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.failure.code).toBe("rate_limited");
      expect(result.failure.retryAfterSeconds).toBe(12);
    }
  });

  it("returns undefined data for a no-content success", async () => {
    const fetchImpl = vi.fn(
      async () => new Response(null, { status: 204 }),
    ) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("removeCurrentUserPhoto");

    expect(result.ok).toBe(true);
    if (result.ok) expect(result.data).toBeUndefined();
  });

  it("reads a binary response when the caller asks for a blob", async () => {
    const fetchImpl = vi.fn(
      async () =>
        new Response(new Uint8Array([1, 2, 3]), {
          status: 200,
          headers: { "Content-Type": "image/png" },
        }),
    ) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("getCurrentUserPhoto", {
      responseType: "blob",
    });

    expect(result.ok).toBe(true);
    if (result.ok) expect(result.data).toBeInstanceOf(Blob);
  });

  it("maps a transport failure to the network failure", async () => {
    const fetchImpl = vi.fn(async () => {
      throw new TypeError("fetch failed");
    }) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("getCurrentUser");

    expect(result.ok).toBe(false);
    if (!result.ok) {
      expect(result.failure.code).toBe("network");
      expect(result.failure.status).toBe(0);
    }
  });

  it("maps an undeclared status to an unexpected failure", async () => {
    const fetchImpl = vi.fn(
      async () => new Response("teapot", { status: 418 }),
    ) as unknown as typeof globalThis.fetch;

    const result = await client(fetchImpl).call("getCurrentUser");

    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.failure.code).toBe("unexpected");
  });
});

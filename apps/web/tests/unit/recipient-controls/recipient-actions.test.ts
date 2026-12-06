import { beforeEach, describe, expect, it, vi } from "vitest";

const apiServer = vi.hoisted(() => ({ getSessionApi: vi.fn() }));
const cache = vi.hoisted(() => ({ revalidatePath: vi.fn() }));
const authSession = vi.hoisted(() => ({ writeSession: vi.fn() }));
const support = vi.hoisted(() => ({ sessionClient: vi.fn() }));
const gateway = vi.hoisted(() => ({ call: vi.fn() }));

vi.mock("next/cache", () => cache);
vi.mock("../../../lib/api/server", () => apiServer);
vi.mock("../../../lib/auth/session", () => authSession);
vi.mock("../../../app/(owner)/friends/action-support", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../../../app/(owner)/friends/action-support")>();
  return { ...actual, sessionClient: support.sessionClient };
});

import {
  blockFriendAction,
  unblockFriendAction,
} from "../../../app/(owner)/friends/actions";
import {
  blockThreadPerson,
  unblockThreadPerson,
} from "../../../app/(owner)/threads/[threadId]/actions";

const SESSION = {
  accessToken: "access-token",
  refreshToken: "refresh-token",
  accessTokenExpiresAt: "2099-01-01T00:00:00.000Z",
  refreshTokenExpiresAt: "2099-01-08T00:00:00.000Z",
};

const BLOCK = {
  id: "block-1",
  userId: "me",
  blockedUserId: "them",
  createdAt: "2026-12-07T09:00:00.000Z",
};

function signedInThread(call: ReturnType<typeof vi.fn>): void {
  apiServer.getSessionApi.mockResolvedValue({ client: { call }, session: SESSION });
}

beforeEach(() => {
  apiServer.getSessionApi.mockReset();
  cache.revalidatePath.mockReset();
  authSession.writeSession.mockReset();
  support.sessionClient.mockReset();
  support.sessionClient.mockResolvedValue({
    ok: true,
    client: { baseUrl: "http://gateway.test", call: gateway.call },
  });
  gateway.call.mockReset();
});

describe("friend block actions (FEAT-010, Screen 9)", () => {
  it("blocks a person and revalidates every surface the block closes", async () => {
    gateway.call.mockResolvedValue({ ok: true, data: BLOCK });

    const result = await blockFriendAction({ blockedUserId: "them" });

    expect(result).toEqual({ ok: true, block: BLOCK });
    expect(gateway.call).toHaveBeenCalledWith("createBlock", {
      body: { blockedUserId: "them" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/home");
  });

  it("rejects a blank account before touching the gateway", async () => {
    const result = await blockFriendAction({ blockedUserId: "  " });

    expect(result).toEqual({ ok: false, code: "invalid" });
    expect(support.sessionClient).not.toHaveBeenCalled();
  });

  it("maps a duplicate block to a screen code", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });

    await expect(blockFriendAction({ blockedUserId: "them" })).resolves.toEqual({
      ok: false,
      code: "conflict",
    });
    expect(cache.revalidatePath).not.toHaveBeenCalled();
  });

  it("removes a block by its identifier", async () => {
    gateway.call.mockResolvedValue({ ok: true, data: undefined });

    const result = await unblockFriendAction({ blockId: "block-1" });

    expect(result).toEqual({ ok: true });
    expect(gateway.call).toHaveBeenCalledWith("deleteBlock", {
      path: { blockId: "block-1" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
  });

  it("reports a missing session without writing", async () => {
    support.sessionClient.mockResolvedValue({ ok: false, code: "session" });

    await expect(unblockFriendAction({ blockId: "block-1" })).resolves.toEqual({
      ok: false,
      code: "session",
    });
    expect(gateway.call).not.toHaveBeenCalled();
  });
});

describe("thread block actions (FEAT-010, Screen 8)", () => {
  it("blocks the other person and revalidates the thread and friends", async () => {
    const call = vi.fn().mockResolvedValue({ ok: true, data: BLOCK });
    signedInThread(call);

    const result = await blockThreadPerson({
      threadId: "thread-1",
      blockedUserId: "them",
    });

    expect(result).toEqual({ ok: true, data: BLOCK });
    expect(call).toHaveBeenCalledWith("createBlock", {
      body: { blockedUserId: "them" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads/thread-1");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/home");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
  });

  it("rejects a block without a thread or account", async () => {
    const call = vi.fn();
    signedInThread(call);

    await expect(
      blockThreadPerson({ threadId: "  ", blockedUserId: "them" }),
    ).resolves.toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    await expect(
      blockThreadPerson({ threadId: "thread-1", blockedUserId: "" }),
    ).resolves.toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("unblocks and revalidates the read-only thread", async () => {
    const call = vi.fn().mockResolvedValue({ ok: true, data: undefined });
    signedInThread(call);

    const result = await unblockThreadPerson({
      threadId: "thread-1",
      blockId: "block-1",
    });

    expect(result).toEqual({ ok: true, data: null });
    expect(call).toHaveBeenCalledWith("deleteBlock", {
      path: { blockId: "block-1" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads/thread-1");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
  });

  it("returns a safe failure without provider detail", async () => {
    const call = vi.fn().mockResolvedValue({
      ok: false,
      failure: {
        code: "unavailable",
        status: 503,
        correlationId: "corr-9",
        problem: {
          type: "about:blank",
          title: "Unavailable",
          status: 503,
          detail: "provider detail must not reach the client",
          correlationId: "corr-9",
        },
      },
    });
    signedInThread(call);

    const result = await unblockThreadPerson({
      threadId: "thread-1",
      blockId: "block-1",
    });

    expect(result).toEqual({
      ok: false,
      failure: { code: "unavailable", status: 503, correlationId: "corr-9" },
    });
    expect(JSON.stringify(result)).not.toContain("provider detail");
  });
});

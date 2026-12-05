import { beforeEach, describe, expect, it, vi } from "vitest";

const navigation = vi.hoisted(() => {
  class RedirectSignal extends Error {
    readonly destination: string;

    constructor(destination: string) {
      super(destination);
      this.destination = destination;
    }
  }

  return {
    RedirectSignal,
    redirect: vi.fn((destination: string): never => {
      throw new RedirectSignal(destination);
    }),
  };
});

const session = vi.hoisted(() => ({
  readSession: vi.fn(),
  writeSession: vi.fn(),
  clearSession: vi.fn(),
}));

const gateway = vi.hoisted(() => ({
  call: vi.fn(),
}));

vi.mock("next/navigation", () => ({ redirect: navigation.redirect }));
vi.mock("../../lib/auth/session", () => session);
vi.mock("../../lib/auth/refresh", () => ({ refreshSessionTokens: vi.fn() }));
vi.mock("../../lib/api/client", () => ({
  createC001Client: () => ({ baseUrl: "http://gateway.test", call: gateway.call }),
  resolveApiBaseUrl: () => "http://gateway.test",
}));

import {
  declineInviteAction,
  resolveInviteAction,
  switchAccountAction,
} from "../../app/(consent)/invite/[token]/consent-actions";

const SESSION = {
  accessToken: "access-token",
  refreshToken: "refresh-token",
  accessTokenExpiresAt: "2030-01-01T00:00:00.000Z",
  refreshTokenExpiresAt: "2030-01-01T00:00:00.000Z",
};

const PENDING_FRIENDSHIP = {
  id: "friendship-1",
  requesterId: "them",
  addresseeId: "me",
  status: "pending",
  shadowConsent: "one_time",
  createdAt: "2026-12-01T10:00:00.000Z",
};

const USER = {
  id: "me",
  displayName: "Jonas Weber",
  email: "jonas@example.com",
  locale: "en-US",
  role: "user",
  status: "active",
  createdAt: "2026-11-01T10:00:00.000Z",
};

beforeEach(() => {
  navigation.redirect.mockClear();
  session.readSession.mockReset();
  session.readSession.mockResolvedValue(SESSION);
  session.writeSession.mockReset();
  session.clearSession.mockReset();
  gateway.call.mockReset();
});

describe("resolveInviteAction", () => {
  it("resolves the invite, accepts the pending friendship, and returns to the requests screen", async () => {
    gateway.call
      .mockResolvedValueOnce({ ok: true, data: PENDING_FRIENDSHIP })
      .mockResolvedValueOnce({ ok: true, data: USER })
      .mockResolvedValueOnce({
        ok: true,
        data: { ...PENDING_FRIENDSHIP, status: "accepted", shadowConsent: "persistent" },
      });

    await expect(
      resolveInviteAction({
        token: "token-1",
        shadowConsent: "persistent",
        idempotencyKey: "key-1",
      }),
    ).rejects.toBeInstanceOf(navigation.RedirectSignal);

    expect(gateway.call).toHaveBeenNthCalledWith(1, "resolveInvite", {
      path: { inviteToken: "token-1" },
      body: { shadowConsent: "persistent" },
      idempotencyKey: "key-1",
    });
    expect(gateway.call).toHaveBeenNthCalledWith(3, "decideFriendship", {
      path: { friendshipId: "friendship-1" },
      body: { status: "accepted", shadowConsent: "persistent" },
    });
    expect(navigation.redirect).toHaveBeenCalledWith("/friends/requests?invite=resolved");
  });

  it("does not decide a friendship whose addressee is another account", async () => {
    gateway.call
      .mockResolvedValueOnce({
        ok: true,
        data: { ...PENDING_FRIENDSHIP, addresseeId: "someone-else" },
      })
      .mockResolvedValueOnce({ ok: true, data: USER });

    await expect(
      resolveInviteAction({
        token: "token-1",
        shadowConsent: "one_time",
        idempotencyKey: "key-1",
      }),
    ).rejects.toBeInstanceOf(navigation.RedirectSignal);

    expect(gateway.call).toHaveBeenCalledTimes(2);
    expect(gateway.call).not.toHaveBeenCalledWith(
      "decideFriendship",
      expect.anything(),
    );
  });

  it("turns a used or expired invitation into a conflict for the screen", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });

    await expect(
      resolveInviteAction({
        token: "token-1",
        shadowConsent: "one_time",
        idempotencyKey: "key-1",
      }),
    ).resolves.toEqual({ ok: false, code: "conflict" });
  });

  it("turns an unknown invitation into the expired state", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "not_found", status: 404 },
    });

    await expect(
      resolveInviteAction({
        token: "token-1",
        shadowConsent: "one_time",
        idempotencyKey: "key-1",
      }),
    ).resolves.toEqual({ ok: false, code: "expired" });
  });

  it("validates the token, key, and scope before reading the session", async () => {
    await expect(
      resolveInviteAction({ token: "", shadowConsent: "one_time", idempotencyKey: "key-1" }),
    ).resolves.toEqual({ ok: false, code: "invalid" });
    expect(session.readSession).not.toHaveBeenCalled();
  });
});

describe("declineInviteAction", () => {
  it("consumes the link and declines the friendship in one operation", async () => {
    gateway.call.mockResolvedValueOnce({
      ok: true,
      data: {
        invite: { id: "invite-1", status: "resolved", expiresAt: "2026-12-08T10:00:00.000Z" },
        friendship: { ...PENDING_FRIENDSHIP, status: "declined", shadowConsent: "none" },
      },
    });

    await expect(
      declineInviteAction({ token: "token-1", idempotencyKey: "key-1" }),
    ).rejects.toBeInstanceOf(navigation.RedirectSignal);

    expect(gateway.call).toHaveBeenCalledTimes(1);
    expect(gateway.call).toHaveBeenCalledWith("declineInvite", {
      path: { inviteToken: "token-1" },
      idempotencyKey: "key-1",
    });
    expect(navigation.redirect).toHaveBeenCalledWith("/friends/requests?invite=declined");
  });

  it("turns a used or expired invitation into a conflict for the screen", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });

    await expect(
      declineInviteAction({ token: "token-1", idempotencyKey: "key-1" }),
    ).resolves.toEqual({ ok: false, code: "conflict" });
    expect(navigation.redirect).not.toHaveBeenCalled();
  });

  it("turns an unknown invitation into the expired state", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "not_found", status: 404 },
    });

    await expect(
      declineInviteAction({ token: "token-1", idempotencyKey: "key-1" }),
    ).resolves.toEqual({ ok: false, code: "expired" });
  });

  it("validates the token and key before reading the session", async () => {
    await expect(
      declineInviteAction({ token: "", idempotencyKey: "key-1" }),
    ).resolves.toEqual({ ok: false, code: "invalid" });
    await expect(
      declineInviteAction({ token: "token-1", idempotencyKey: "" }),
    ).resolves.toEqual({ ok: false, code: "invalid" });
    expect(session.readSession).not.toHaveBeenCalled();
  });
});

describe("switchAccountAction", () => {
  it("clears the session and returns to this invitation after sign-in", async () => {
    await expect(switchAccountAction("/invite/token-1")).rejects.toBeInstanceOf(
      navigation.RedirectSignal,
    );

    expect(session.clearSession).toHaveBeenCalledTimes(1);
    expect(navigation.redirect).toHaveBeenCalledWith(
      `/welcome?next=${encodeURIComponent("/invite/token-1")}`,
    );
  });

  it("refuses an external return target", async () => {
    await expect(switchAccountAction("https://evil.test")).rejects.toBeInstanceOf(
      navigation.RedirectSignal,
    );

    expect(navigation.redirect).toHaveBeenCalledWith(
      `/welcome?next=${encodeURIComponent("/friends")}`,
    );
  });
});

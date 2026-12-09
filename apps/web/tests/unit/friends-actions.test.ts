import { beforeEach, describe, expect, it, vi } from "vitest";

const support = vi.hoisted(() => ({
  sessionClient: vi.fn(),
}));

const cache = vi.hoisted(() => ({
  revalidatePath: vi.fn(),
}));

const gateway = vi.hoisted(() => ({
  call: vi.fn(),
}));

vi.mock("next/cache", () => cache);
vi.mock("../../app/(owner)/friends/action-support", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../../app/(owner)/friends/action-support")>();
  return { ...actual, sessionClient: support.sessionClient };
});

import {
  createInviteAction,
  decideFriendshipAction,
  revokeFriendshipAction,
  updateFriendshipConsentAction,
} from "../../app/(owner)/friends/actions";
import { inviteItem } from "./friends-fixtures";

beforeEach(() => {
  support.sessionClient.mockReset();
  support.sessionClient.mockResolvedValue({
    ok: true,
    client: { baseUrl: "http://gateway.test", call: gateway.call },
  });
  gateway.call.mockReset();
  cache.revalidatePath.mockReset();
});

describe("decideFriendshipAction", () => {
  it("accepts with the chosen scope and revalidates both friend screens (FEAT-003)", async () => {
    gateway.call.mockResolvedValue({
      ok: true,
      data: {
        id: "friendship-1",
        requesterId: "them",
        addresseeId: "me",
        status: "accepted",
        shadowConsent: "persistent",
        createdAt: "2026-11-20T10:00:00.000Z",
      },
    });

    const result = await decideFriendshipAction({
      friendshipId: "friendship-1",
      accept: true,
      shadowConsent: "persistent",
    });

    expect(result).toEqual({ ok: true });
    expect(gateway.call).toHaveBeenCalledWith("decideFriendship", {
      path: { friendshipId: "friendship-1" },
      body: { status: "accepted", shadowConsent: "persistent" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/requests");
  });

  it("declines without a consent scope or a reason", async () => {
    gateway.call.mockResolvedValue({
      ok: true,
      data: {
        id: "friendship-1",
        requesterId: "them",
        addresseeId: "me",
        status: "declined",
        shadowConsent: "none",
        createdAt: "2026-11-20T10:00:00.000Z",
      },
    });

    await decideFriendshipAction({
      friendshipId: "friendship-1",
      accept: false,
      shadowConsent: "one_time",
    });

    expect(gateway.call).toHaveBeenCalledWith("decideFriendship", {
      path: { friendshipId: "friendship-1" },
      body: { status: "declined" },
    });
  });

  it("rejects an unknown consent value before touching the gateway", async () => {
    const result = await decideFriendshipAction({
      friendshipId: "friendship-1",
      accept: true,
      shadowConsent: "forever",
    });

    expect(result).toEqual({ ok: false, code: "invalid" });
    expect(support.sessionClient).not.toHaveBeenCalled();
  });

  it("maps a gateway failure to a screen code", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });

    await expect(
      decideFriendshipAction({
        friendshipId: "friendship-1",
        accept: true,
        shadowConsent: "one_time",
      }),
    ).resolves.toEqual({ ok: false, code: "offline" });
  });

  it("reports a missing session without deciding", async () => {
    support.sessionClient.mockResolvedValue({ ok: false, code: "session" });

    await expect(
      decideFriendshipAction({
        friendshipId: "friendship-1",
        accept: true,
        shadowConsent: "one_time",
      }),
    ).resolves.toEqual({ ok: false, code: "session" });
    expect(gateway.call).not.toHaveBeenCalled();
  });
});

describe("updateFriendshipConsentAction", () => {
  const accepted = {
    id: "friendship-1",
    requesterId: "them",
    addresseeId: "me",
    status: "accepted",
    shadowConsent: "persistent",
    createdAt: "2026-10-01T10:00:00.000Z",
  } as const;

  it("saves the chosen scope through PATCH and revalidates both sides (FEAT-003)", async () => {
    gateway.call.mockResolvedValue({ ok: true, data: accepted });

    const result = await updateFriendshipConsentAction({
      friendshipId: "friendship-1",
      shadowConsent: "persistent",
    });

    expect(result).toEqual({ ok: true, friendship: accepted });
    expect(gateway.call).toHaveBeenCalledWith("updateFriendship", {
      path: { friendshipId: "friendship-1" },
      body: { shadowConsent: "persistent" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/home");
  });

  it("withdraws with none, which closes the open threads at the gateway (FEAT-010)", async () => {
    gateway.call.mockResolvedValue({
      ok: true,
      data: { ...accepted, shadowConsent: "none" },
    });

    await updateFriendshipConsentAction({
      friendshipId: "friendship-1",
      shadowConsent: "none",
    });

    expect(gateway.call).toHaveBeenCalledWith("updateFriendship", {
      path: { friendshipId: "friendship-1" },
      body: { shadowConsent: "none" },
    });
  });

  it("rejects an unknown scope before touching the gateway", async () => {
    const result = await updateFriendshipConsentAction({
      friendshipId: "friendship-1",
      shadowConsent: "forever",
    });

    expect(result).toEqual({ ok: false, code: "invalid" });
    expect(support.sessionClient).not.toHaveBeenCalled();
  });

  it("maps a forbidden change to a screen code", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "forbidden", status: 403 },
    });

    await expect(
      updateFriendshipConsentAction({
        friendshipId: "friendship-1",
        shadowConsent: "one_time",
      }),
    ).resolves.toEqual({ ok: false, code: "forbidden" });
  });
});

describe("revokeFriendshipAction", () => {
  it("removes the friend with DELETE and revalidates every surface it touches (EVT-037)", async () => {
    gateway.call.mockResolvedValue({ ok: true, data: undefined });

    const result = await revokeFriendshipAction({ friendshipId: "friendship-1" });

    expect(result).toEqual({ ok: true });
    expect(gateway.call).toHaveBeenCalledWith("revokeFriendship", {
      path: { friendshipId: "friendship-1" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/requests");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/home");
  });

  it("rejects a blank friendship id before calling the gateway", async () => {
    const result = await revokeFriendshipAction({ friendshipId: "  " });

    expect(result).toEqual({ ok: false, code: "invalid" });
    expect(gateway.call).not.toHaveBeenCalled();
  });

  it("reports a failed removal so the confirmation can stay open", async () => {
    gateway.call.mockResolvedValue({
      ok: false,
      failure: { code: "network", status: 0 },
    });

    await expect(
      revokeFriendshipAction({ friendshipId: "friendship-1" }),
    ).resolves.toEqual({ ok: false, code: "offline" });
  });
});

describe("createInviteAction", () => {
  it("creates a link invitation and returns its one-time token (EVT-005 at the gateway)", async () => {
    gateway.call.mockResolvedValue({
      ok: true,
      data: { invite: inviteItem("invite-1"), token: "token-1" },
    });

    const result = await createInviteAction();

    expect(result).toMatchObject({ ok: true, token: "token-1" });
    expect(gateway.call).toHaveBeenCalledWith("createInvite", { body: {} });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/invite");
  });

  it("sends the email when one is given", async () => {
    gateway.call.mockResolvedValue({
      ok: true,
      data: { invite: inviteItem("invite-1", { invitedEmail: "friend@example.com" }), token: "token-1" },
    });

    await createInviteAction({ invitedEmail: " friend@example.com " });

    expect(gateway.call).toHaveBeenCalledWith("createInvite", {
      body: { invitedEmail: "friend@example.com" },
    });
  });

  it("rejects a malformed email before creating anything", async () => {
    const result = await createInviteAction({ invitedEmail: "not-an-email" });

    expect(result).toEqual({ ok: false, code: "invalid" });
    expect(gateway.call).not.toHaveBeenCalled();
  });
});

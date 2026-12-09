import { beforeEach, describe, expect, it, vi } from "vitest";

const support = vi.hoisted(() => ({ sessionClient: vi.fn() }));
const cache = vi.hoisted(() => ({ revalidatePath: vi.fn() }));
const gateway = vi.hoisted(() => ({ call: vi.fn() }));

vi.mock("next/cache", () => cache);
vi.mock("../../app/(owner)/friends/action-support", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../../app/(owner)/friends/action-support")>();
  return { ...actual, sessionClient: support.sessionClient };
});

import {
  addGroupMemberAction,
  createGroupAction,
  deleteGroupAction,
  removeGroupMemberAction,
  renameGroupAction,
} from "../../app/(owner)/friends/group-actions";

const GROUP = {
  id: "group-1",
  ownerId: "me",
  name: "Neighbors",
  createdAt: "2026-12-09T09:00:00.000Z",
};

function rule(
  id: string,
  scopeType: "group" | "relationship" | "global",
  scopeId?: string,
) {
  return {
    id,
    userId: "me",
    scopeType,
    ...(scopeId === undefined ? {} : { scopeId }),
    actionCategory: "scheduling",
    decision: "allow",
    approvalWindowMinutes: 1440,
    createdAt: "2026-12-09T09:00:00.000Z",
    updatedAt: "2026-12-09T09:00:00.000Z",
  };
}

beforeEach(() => {
  support.sessionClient.mockReset().mockResolvedValue({
    ok: true,
    client: { baseUrl: "http://gateway.test", call: gateway.call },
  });
  gateway.call.mockReset();
  cache.revalidatePath.mockReset();
});

describe("createGroupAction (Screen 25; FEAT-005)", () => {
  it("rejects an empty or over-long name before touching the gateway", async () => {
    await expect(createGroupAction({ name: "   " })).resolves.toEqual({
      ok: false,
      code: "invalid",
    });
    await expect(createGroupAction({ name: "x".repeat(61) })).resolves.toEqual({
      ok: false,
      code: "invalid",
    });
    expect(support.sessionClient).not.toHaveBeenCalled();
  });

  it("refuses a duplicate name and names the group that holds it", async () => {
    gateway.call.mockResolvedValueOnce({ ok: true, data: { items: [GROUP], nextCursor: null } });

    await expect(createGroupAction({ name: " neighbors " })).resolves.toEqual({
      ok: false,
      code: "duplicate",
      duplicateName: "Neighbors",
    });
    expect(gateway.call).not.toHaveBeenCalledWith("createFriendGroup", expect.anything());
  });

  it("creates an empty group and revalidates the friend and policy views", async () => {
    gateway.call
      .mockResolvedValueOnce({ ok: true, data: { items: [], nextCursor: null } })
      .mockResolvedValueOnce({ ok: true, data: GROUP });

    await expect(createGroupAction({ name: " Neighbors " })).resolves.toEqual({
      ok: true,
      group: GROUP,
    });
    expect(gateway.call).toHaveBeenCalledWith("createFriendGroup", {
      body: { name: "Neighbors" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/groups");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/settings/policy", "layout");
  });

  it("maps a contract conflict to a duplicate name", async () => {
    gateway.call
      .mockResolvedValueOnce({ ok: true, data: { items: [], nextCursor: null } })
      .mockResolvedValueOnce({ ok: false, failure: { code: "conflict", status: 409 } });

    await expect(createGroupAction({ name: "Neighbors" })).resolves.toEqual({
      ok: false,
      code: "duplicate",
      duplicateName: "Neighbors",
    });
  });
});

describe("renameGroupAction (Screen 26)", () => {
  it("renames the group and never treats its own name as a duplicate", async () => {
    gateway.call
      .mockResolvedValueOnce({ ok: true, data: { items: [GROUP], nextCursor: null } })
      .mockResolvedValueOnce({ ok: true, data: { ...GROUP, name: "Family" } });

    await expect(
      renameGroupAction({ groupId: "group-1", name: " Family " }),
    ).resolves.toEqual({ ok: true, group: { ...GROUP, name: "Family" } });
    expect(gateway.call).toHaveBeenCalledWith("updateFriendGroup", {
      path: { groupId: "group-1" },
      body: { name: "Family" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/groups/group-1");
  });

  it("refuses another group's name", async () => {
    gateway.call.mockResolvedValueOnce({
      ok: true,
      data: {
        items: [GROUP, { ...GROUP, id: "group-2", name: "Family" }],
        nextCursor: null,
      },
    });

    await expect(
      renameGroupAction({ groupId: "group-1", name: "Family" }),
    ).resolves.toEqual({ ok: false, code: "duplicate", duplicateName: "Family" });
  });

  it("reports a vanished group as missing", async () => {
    gateway.call
      .mockResolvedValueOnce({ ok: true, data: { items: [GROUP], nextCursor: null } })
      .mockResolvedValueOnce({ ok: false, failure: { code: "not_found", status: 404 } });

    await expect(
      renameGroupAction({ groupId: "group-1", name: "Family" }),
    ).resolves.toEqual({ ok: false, code: "missing" });
  });
});

describe("group membership", () => {
  it("adds an accepted friend", async () => {
    gateway.call.mockResolvedValueOnce({
      ok: true,
      data: { id: "m1", groupId: "group-1", userId: "them", addedAt: "2026-12-09T09:00:00.000Z" },
    });

    await expect(
      addGroupMemberAction({ groupId: "group-1", userId: "them" }),
    ).resolves.toEqual({ ok: true });
    expect(gateway.call).toHaveBeenCalledWith("addFriendGroupMember", {
      path: { groupId: "group-1" },
      body: { userId: "them" },
    });
  });

  it("removes a member without touching the group", async () => {
    gateway.call.mockResolvedValueOnce({ ok: true, data: undefined });

    await expect(
      removeGroupMemberAction({ groupId: "group-1", userId: "them" }),
    ).resolves.toEqual({ ok: true });
    expect(gateway.call).toHaveBeenCalledWith("removeFriendGroupMember", {
      path: { groupId: "group-1", userId: "them" },
    });
    expect(gateway.call).not.toHaveBeenCalledWith("deleteFriendGroup", expect.anything());
  });
});

describe("deleteGroupAction (Screen 26; FEAT-005)", () => {
  it("deletes an empty group without reading any rule", async () => {
    gateway.call.mockResolvedValueOnce({ ok: true, data: undefined });

    await expect(deleteGroupAction("group-1")).resolves.toEqual({ ok: true });
    expect(gateway.call).not.toHaveBeenCalledWith("listPolicyRules", expect.anything());
    expect(cache.revalidatePath).toHaveBeenCalledWith("/friends/groups");
  });

  it("removes the group-scoped rules when the contract refuses the delete", async () => {
    gateway.call.mockImplementation((operation: string) => {
      if (operation === "deleteFriendGroup") {
        const calls = gateway.call.mock.calls.filter(
          ([name]) => name === "deleteFriendGroup",
        ).length;
        return Promise.resolve(
          calls === 1
            ? { ok: false, failure: { code: "conflict", status: 409 } }
            : { ok: true, data: undefined },
        );
      }
      if (operation === "listPolicyRules") {
        return Promise.resolve({
          ok: true,
          data: {
            items: [
              rule("rule-group", "group", "group-1"),
              rule("rule-other-group", "group", "group-2"),
              rule("rule-friend", "relationship", "friendship-1"),
            ],
            nextCursor: null,
          },
        });
      }
      return Promise.resolve({ ok: true, data: undefined });
    });

    await expect(deleteGroupAction("group-1")).resolves.toEqual({ ok: true });

    expect(
      gateway.call.mock.calls.filter(([name]) => name === "deletePolicyRule"),
    ).toEqual([["deletePolicyRule", { path: { ruleId: "rule-group" } }]]);
    expect(
      gateway.call.mock.calls.filter(([name]) => name === "deleteFriendGroup"),
    ).toHaveLength(2);
  });

  it("keeps the dialog open on a failed delete", async () => {
    gateway.call.mockResolvedValueOnce({
      ok: false,
      failure: { code: "server_error", status: 500 },
    });

    await expect(deleteGroupAction("group-1")).resolves.toEqual({
      ok: false,
      code: "unavailable",
    });
  });
});

import { beforeEach, describe, expect, it, vi } from "vitest";

const apiServer = vi.hoisted(() => ({ getSessionApi: vi.fn() }));
const cache = vi.hoisted(() => ({ revalidatePath: vi.fn() }));
const authSession = vi.hoisted(() => ({ writeSession: vi.fn() }));

vi.mock("../../lib/api/server", () => apiServer);
vi.mock("next/cache", () => cache);
vi.mock("../../lib/auth/session", () => authSession);

import {
  cancelThreadProposal,
  decideThreadApproval,
  saveThreadProposalDraft,
  sendThreadMessage,
  sendThreadProposal,
  setThreadPaused,
  submitThreadReport,
  takeOverThread,
  withdrawThreadConsent,
} from "../../app/(owner)/threads/[threadId]/actions";

const SESSION = {
  accessToken: "access-token",
  refreshToken: "refresh-token",
  accessTokenExpiresAt: "2099-01-01T00:00:00.000Z",
  refreshTokenExpiresAt: "2099-01-08T00:00:00.000Z",
};

const MESSAGE = {
  id: "m1",
  threadId: "t1",
  senderType: "human",
  senderUserId: "u1",
  body: "Dinner at 7?",
  disclosureLabel: "",
  status: "delivered",
  createdAt: "2025-12-05T10:00:00.000Z",
};

const ACTION = {
  id: "a1",
  threadId: "t1",
  actorShadowId: "s1",
  ownerUserId: "u1",
  category: "scheduling",
  targetService: "calendar",
  description: "Book a table for two on Saturday at 7:00 PM.",
  riskLevel: "medium",
  status: "proposed",
  reversible: true,
  costCents: 1250,
  createdAt: "2025-12-05T10:00:00.000Z",
};

const APPROVAL = {
  id: "ap1",
  actionId: "a1",
  ownerUserId: "u1",
  status: "approved",
  createdAt: "2025-12-05T10:00:00.000Z",
  expiresAt: "2025-12-06T10:00:00.000Z",
};

function signedIn(call: ReturnType<typeof vi.fn>): void {
  apiServer.getSessionApi.mockResolvedValue({ client: { call }, session: SESSION });
}

beforeEach(() => {
  apiServer.getSessionApi.mockReset();
  cache.revalidatePath.mockReset();
  authSession.writeSession.mockReset();
});

describe("thread actions", () => {
  it("rejects a blank message before calling the gateway", async () => {
    const call = vi.fn();
    signedIn(call);

    const result = await sendThreadMessage({
      threadId: "t1",
      body: "   ",
      idempotencyKey: "key-1",
    });

    expect(result).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("sends the owner's message with its idempotency key and revalidates the thread", async () => {
    const call = vi.fn().mockResolvedValue({ ok: true, data: MESSAGE });
    signedIn(call);

    const result = await sendThreadMessage({
      threadId: "t1",
      body: "  Dinner at 7?  ",
      idempotencyKey: "key-1",
    });

    expect(result).toEqual({ ok: true, data: MESSAGE });
    expect(call).toHaveBeenCalledWith("createMessage", {
      path: { threadId: "t1" },
      body: { body: "Dinner at 7?" },
      idempotencyKey: "key-1",
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads/t1");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
  });

  it("returns a safe typed failure without provider detail", async () => {
    const call = vi.fn().mockResolvedValue({
      ok: false,
      failure: {
        code: "conflict",
        status: 409,
        correlationId: "corr-1",
        problem: {
          type: "about:blank",
          title: "Conflict",
          status: 409,
          detail: "provider detail that must not reach the client",
          correlationId: "corr-1",
        },
      },
    });
    signedIn(call);

    const result = await sendThreadMessage({
      threadId: "t1",
      body: "Dinner at 7?",
      idempotencyKey: "key-2",
    });

    expect(result).toEqual({
      ok: false,
      failure: { code: "conflict", status: 409, correlationId: "corr-1" },
    });
    expect(JSON.stringify(result)).not.toContain("provider detail");
  });

  it("pauses a thread with the contract's status body", async () => {
    const thread = { id: "t1", status: "paused" };
    const call = vi.fn().mockResolvedValue({ ok: true, data: thread });
    signedIn(call);

    const result = await setThreadPaused({ threadId: "t1", paused: true });

    expect(result).toEqual({ ok: true, data: thread });
    expect(call).toHaveBeenCalledWith("updateThread", {
      path: { threadId: "t1" },
      body: { status: "paused" },
    });
  });

  it("decides an approval and projects the decision response", async () => {
    const decision = {
      approval: APPROVAL,
      action: { ...ACTION, status: "approved" },
    };
    const call = vi.fn().mockResolvedValue({ ok: true, data: decision });
    signedIn(call);

    const result = await decideThreadApproval({
      threadId: "t1",
      approvalId: "ap1",
      status: "approved",
      idempotencyKey: "key-3",
    });

    expect(result).toEqual({ ok: true, data: decision });
    expect(call).toHaveBeenCalledWith("decideApproval", {
      path: { approvalId: "ap1" },
      body: { status: "approved" },
      idempotencyKey: "key-3",
    });
  });

  it("sends the revision-5 edit envelope and keeps both action versions", async () => {
    const edited = { ...ACTION, status: "approved", description: "Book a table for four on Saturday at 8:00 PM.", costCents: 1800 };
    const decision = {
      approval: APPROVAL,
      action: edited,
      previousAction: ACTION,
    };
    const call = vi.fn().mockResolvedValue({ ok: true, data: decision });
    signedIn(call);

    const result = await decideThreadApproval({
      threadId: "t1",
      approvalId: "ap1",
      status: "approved",
      idempotencyKey: "key-4",
      edits: {
        description: "  Book a table for four on Saturday at 8:00 PM.  ",
        costCents: 1800,
      },
    });

    expect(call).toHaveBeenCalledWith("decideApproval", {
      path: { approvalId: "ap1" },
      body: {
        status: "approved",
        edits: {
          description: "Book a table for four on Saturday at 8:00 PM.",
          costCents: 1800,
        },
      },
      idempotencyKey: "key-4",
    });
    expect(result).toEqual({ ok: true, data: decision });
  });

  it("refuses edits on a denied decision or an edit that changes nothing", async () => {
    const call = vi.fn();
    signedIn(call);

    const denied = await decideThreadApproval({
      threadId: "t1",
      approvalId: "ap1",
      status: "denied",
      idempotencyKey: "key-5",
      edits: { costCents: 1800 },
    });
    const empty = await decideThreadApproval({
      threadId: "t1",
      approvalId: "ap1",
      status: "approved",
      idempotencyKey: "key-6",
      edits: {},
    });

    expect(denied).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(empty).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("rejects an edit outside the Action schema", async () => {
    const call = vi.fn();
    signedIn(call);

    const result = await decideThreadApproval({
      threadId: "t1",
      approvalId: "ap1",
      status: "approved",
      idempotencyKey: "key-7",
      edits: { costCents: -1 },
    });

    expect(result).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("requires report detail before creating a report", async () => {
    const call = vi.fn();
    signedIn(call);

    const result = await submitThreadReport({
      threadId: "t1",
      category: "harassment",
      detail: "  ",
    });

    expect(result).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("withdraws consent by setting the friendship scope to none", async () => {
    const friendship = { id: "f1", shadowConsent: "none" };
    const call = vi.fn().mockResolvedValue({ ok: true, data: friendship });
    signedIn(call);

    const result = await withdrawThreadConsent({ threadId: "t1", friendshipId: "f1" });

    expect(result).toEqual({ ok: true, data: friendship });
    expect(call).toHaveBeenCalledWith("updateFriendship", {
      path: { friendshipId: "f1" },
      body: { shadowConsent: "none" },
    });
  });

  it("takes over the thread through the contract's takeover operation", async () => {
    const thread = { thread: { id: "t1" } };
    const call = vi.fn().mockResolvedValue({ ok: true, data: thread });
    signedIn(call);

    const result = await takeOverThread({ threadId: "t1" });

    expect(result).toEqual({ ok: true, data: thread });
    expect(call).toHaveBeenCalledWith("takeOverThread", { path: { threadId: "t1" } });
  });

  it("sends a proposal and revalidates the hub, the list, and the opened thread", async () => {
    const sent = {
      proposal: { id: "p1", status: "confirmed", threadId: "t9" },
      thread: { id: "t9", kind: "shadow_shadow", status: "active" },
      message: MESSAGE,
    };
    const call = vi.fn().mockResolvedValue({ ok: true, data: sent });
    signedIn(call);

    const result = await sendThreadProposal({ threadId: "t1", proposalId: "p1" });

    expect(result).toEqual({ ok: true, data: sent });
    expect(call).toHaveBeenCalledWith("sendThreadProposal", {
      path: { threadProposalId: "p1" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads/t1");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads/t9");
    expect(cache.revalidatePath).toHaveBeenCalledWith("/home");
  });

  it("keeps a refused proposal proposed and returns its typed conflict", async () => {
    const call = vi.fn().mockResolvedValue({
      ok: false,
      failure: { code: "conflict", status: 409 },
    });
    signedIn(call);

    const result = await sendThreadProposal({ threadId: "t1", proposalId: "p1" });

    expect(result).toEqual({ ok: false, failure: { code: "conflict", status: 409 } });
    expect(cache.revalidatePath).not.toHaveBeenCalled();
  });

  it("saves an edited draft with the trimmed body and the 4,000 character ceiling", async () => {
    const updated = { id: "p1", status: "proposed", draftBody: "Dinner on Friday?" };
    const call = vi.fn().mockResolvedValue({ ok: true, data: updated });
    signedIn(call);

    const result = await saveThreadProposalDraft({
      threadId: "t1",
      proposalId: "p1",
      draftBody: "  Dinner on Friday?  ",
    });

    expect(result).toEqual({ ok: true, data: updated });
    expect(call).toHaveBeenCalledWith("updateThreadProposal", {
      path: { threadProposalId: "p1" },
      body: { draftBody: "Dinner on Friday?" },
    });

    const tooLong = await saveThreadProposalDraft({
      threadId: "t1",
      proposalId: "p1",
      draftBody: "a".repeat(4001),
    });
    expect(tooLong).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
  });

  it("cancels a proposal without opening a thread", async () => {
    const cancelled = { id: "p1", status: "cancelled" };
    const call = vi.fn().mockResolvedValue({ ok: true, data: cancelled });
    signedIn(call);

    const result = await cancelThreadProposal({ threadId: "t1", proposalId: "p1" });

    expect(result).toEqual({ ok: true, data: cancelled });
    expect(call).toHaveBeenCalledWith("cancelThreadProposal", {
      path: { threadProposalId: "p1" },
    });
    expect(cache.revalidatePath).toHaveBeenCalledWith("/threads");
  });

  it("refuses a proposal action without a proposal identifier", async () => {
    const call = vi.fn();
    signedIn(call);

    expect(await sendThreadProposal({ threadId: "t1", proposalId: "" })).toEqual({
      ok: false,
      failure: { code: "validation", status: 422 },
    });
    expect(
      await cancelThreadProposal({ threadId: "t1", proposalId: "" }),
    ).toEqual({ ok: false, failure: { code: "validation", status: 422 } });
    expect(call).not.toHaveBeenCalled();
  });

  it("refuses a write without a usable session", async () => {
    apiServer.getSessionApi.mockResolvedValue(null);
    const send = vi.fn();

    const result = await sendThreadMessage({
      threadId: "t1",
      body: "Dinner at 7?",
      idempotencyKey: "key-4",
    });

    expect(result).toEqual({
      ok: false,
      failure: { code: "unauthenticated", status: 401 },
    });
    expect(send).not.toHaveBeenCalled();
  });

  it("maps a thrown request to the offline failure", async () => {
    const call = vi.fn().mockRejectedValue(new Error("socket closed"));
    signedIn(call);

    const result = await setThreadPaused({ threadId: "t1", paused: false });

    expect(result).toEqual({ ok: false, failure: { code: "network", status: 0 } });
  });
});

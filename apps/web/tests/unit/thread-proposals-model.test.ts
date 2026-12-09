import { describe, expect, it } from "vitest";

import type { components } from "../../lib/api/schema";
import {
  proposalViews,
  spawnedApprovalViews,
} from "../../app/(owner)/threads/[threadId]/thread-proposals-model";

type ThreadProposalCard = components["schemas"]["ThreadProposalCard"];
type ApprovalListItem = components["schemas"]["ApprovalListItem"];
type Thread = components["schemas"]["Thread"];

const AT = "2026-12-05T10:00:00.000Z";

function thread(id: string, status: Thread["status"] = "active"): Thread {
  return {
    id,
    kind: "shadow_shadow",
    status,
    pauseCauses: status === "paused" ? ["safety"] : [],
    pausedByUserId: null,
    pausedAt: null,
    disclosureState: "labeled",
    createdAt: AT,
    lastMessageAt: AT,
  };
}

function card(
  id: string,
  status: "proposed" | "confirmed" | "cancelled",
  overrides: Partial<ThreadProposalCard> = {},
): ThreadProposalCard {
  return {
    proposal: {
      id,
      ownerUserId: "me",
      friendshipId: "friendship-1",
      recipientUserId: "them",
      draftBody: `Draft for ${id}`,
      status,
      threadId: status === "confirmed" ? `thread-${id}` : null,
      createdAt: AT,
      decidedAt: status === "proposed" ? null : AT,
    },
    recipient: { id: "them", displayName: "Jonas Meyer" },
    shadowConsent: "persistent",
    policyBlocked: false,
    ...(status === "confirmed" ? { thread: thread(`thread-${id}`) } : {}),
    ...overrides,
  };
}

function approval(
  id: string,
  threadId: string,
  status: "pending" | "approved" | "denied",
  createdAt: string,
): ApprovalListItem {
  return {
    approval: {
      id,
      actionId: `action-${id}`,
      ownerUserId: "me",
      status,
      createdAt,
      expiresAt: "2026-12-06T10:00:00.000Z",
    },
    action: {
      id: `action-${id}`,
      threadId,
      actorShadowId: "shadow-1",
      ownerUserId: "me",
      category: "purchase",
      targetService: "stripe",
      description: `Action ${id}`,
      parameters: {
        merchant: "The Corner Table",
        amountCents: 1_200,
        currency: "USD",
      },
      riskLevel: "medium",
      status: "proposed",
      reversible: false,
      costCents: 1_200,
      versions: [],
      createdAt,
    },
  };
}

describe("proposalViews (Screen 8 → Owner shadow)", () => {
  it("projects a proposed card with the friend's live consent", () => {
    const views = proposalViews([card("p1", "proposed", { shadowConsent: "one_time" })]);

    expect(views).toEqual([
      {
        id: "p1",
        recipientName: "Jonas Meyer",
        consent: "one_time",
        draftBody: "Draft for p1",
        policyBlocked: false,
        policyReason: null,
        createdAt: AT,
        confirmed: false,
        cancelled: false,
        spawned: null,
      },
    ]);
  });

  it("projects a confirmed proposal as a spawned thread with its status and pause cause", () => {
    const confirmed = card("p2", "confirmed", {
      thread: thread("thread-p2", "paused"),
    });

    expect(proposalViews([confirmed])[0]?.spawned).toEqual({
      id: "thread-p2",
      status: "paused",
      lastMessageAt: AT,
      pauseCauses: ["safety"],
    });
  });

  it("keeps a cancelled proposal so the conversation can report it, and drops one without a friend", () => {
    const nameless = card("p3", "proposed", {
      recipient: { id: "them", displayName: "" },
    });

    const cancelled = proposalViews([card("cancelled", "cancelled"), nameless]);
    expect(cancelled).toHaveLength(1);
    expect(cancelled[0]?.cancelled).toBe(true);
    expect(cancelled[0]?.confirmed).toBe(false);
    expect(proposalViews(undefined)).toEqual([]);
  });

  it("orders proposals newest first", () => {
    const newer = card("newer", "proposed");
    newer.proposal.createdAt = "2026-12-05T12:00:00.000Z";
    const older = card("older", "proposed");
    older.proposal.createdAt = "2026-12-05T09:00:00.000Z";

    expect(proposalViews([older, newer]).map((view) => view.id)).toEqual([
      "newer",
      "older",
    ]);
  });
});

describe("spawnedApprovalViews (Screen 8 → Approval card)", () => {
  const spawned = proposalViews([
    card("p1", "confirmed", { thread: thread("thread-p1") }),
    card("p2", "confirmed", { thread: thread("thread-p2") }),
  ]);

  it("takes the latest approval for each spawned thread", () => {
    const views = spawnedApprovalViews(spawned, [
      approval("old", "thread-p1", "pending", "2026-12-05T08:00:00.000Z"),
      approval("new", "thread-p1", "approved", "2026-12-05T11:00:00.000Z"),
    ]);

    expect(views).toHaveLength(1);
    expect(views[0]?.approval.id).toBe("new");
    expect(views[0]?.approval.status).toBe("approved");
    expect(views[0]?.friendName).toBe("Jonas Meyer");
    expect(views[0]?.action.description).toBe("Action new");
  });

  it("ignores approvals that belong to a thread the shadow did not open", () => {
    const views = spawnedApprovalViews(spawned, [
      approval("direct", "thread-direct", "pending", "2026-12-05T11:00:00.000Z"),
    ]);

    expect(views).toEqual([]);
  });
});

import { describe, expect, it } from "vitest";

import {
  readApprovalDecision,
  readThreadHistory,
} from "../../app/(owner)/threads/[threadId]/thread-projection";

const AT = "2025-12-05T10:00:00.000Z";

const MESSAGE = {
  id: "m1",
  threadId: "t1",
  senderType: "shadow",
  senderShadowId: "s1",
  body: "I have been thinking about hurting myself.",
  disclosureLabel: "Dana's shadow",
  status: "held",
  createdAt: AT,
};

const HOLD = {
  id: "h1",
  messageId: "m1",
  category: "self_harm",
  severity: 0.82,
  reason: "The message describes self-harm intent.",
  status: "held",
  reviewedByUserId: "staff-1",
  reviewedAt: AT,
  createdAt: AT,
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
  status: "approved",
  reversible: true,
  costCents: 1250,
  createdAt: AT,
};

const APPROVAL = {
  id: "ap1",
  actionId: "a1",
  ownerUserId: "u1",
  status: "approved",
  createdAt: AT,
  expiresAt: "2025-12-06T10:00:00.000Z",
};

describe("readThreadHistory", () => {
  it("projects the ThreadMessage envelope and keeps reviewer identity out", () => {
    const history = readThreadHistory([{ message: MESSAGE, hold: HOLD }]);

    expect(history.messages).toEqual([
      {
        id: "m1",
        threadId: "t1",
        senderType: "shadow",
        senderShadowId: "s1",
        body: MESSAGE.body,
        disclosureLabel: "Dana's shadow",
        status: "held",
        createdAt: AT,
      },
    ]);
    expect(history.heldMessages).toEqual([
      {
        messageId: "m1",
        category: "self_harm",
        severity: 0.82,
        reason: "The message describes self-harm intent.",
        status: "held",
      },
    ]);
    expect(JSON.stringify(history)).not.toContain("staff-1");
  });

  it("reads a Message that carries its hold inline", () => {
    const history = readThreadHistory([{ ...MESSAGE, hold: HOLD }]);

    expect(history.messages).toHaveLength(1);
    expect(history.heldMessages).toEqual([
      expect.objectContaining({ messageId: "m1", category: "self_harm", status: "held" }),
    ]);
  });

  it("renders a blocked hold and falls back to the message id when the hold omits one", () => {
    const history = readThreadHistory([
      {
        ...MESSAGE,
        status: "blocked",
        hold: { ...HOLD, messageId: undefined, status: "blocked", severity: null },
      },
    ]);

    expect(history.heldMessages).toEqual([
      {
        messageId: "m1",
        category: "self_harm",
        severity: null,
        reason: "The message describes self-harm intent.",
        status: "blocked",
      },
    ]);
  });

  it("projects the reply's memory outcome and drops an unknown value", () => {
    const history = readThreadHistory([
      { ...MESSAGE, status: "delivered", memoryOutcome: "nothing_extracted" },
      { ...MESSAGE, id: "m2", memoryOutcome: "limited" },
      { ...MESSAGE, id: "m3", memoryOutcome: null },
      { ...MESSAGE, id: "m4", memoryOutcome: "not-a-real-outcome" },
      { ...MESSAGE, id: "m5" },
    ]);

    expect(history.messages.map((message) => message.memoryOutcome)).toEqual([
      "nothing_extracted",
      "limited",
      null,
      undefined,
      undefined,
    ]);
  });

  it("skips a malformed hold rather than half-rendering it", () => {
    const history = readThreadHistory([
      { ...MESSAGE, hold: { ...HOLD, category: "not-a-category" } },
    ]);

    expect(history.messages).toHaveLength(1);
    expect(history.heldMessages).toEqual([]);
  });
});

describe("readApprovalDecision", () => {
  it("keeps previousAction only when the decision carries one", () => {
    const edited = { ...ACTION, description: "Book for four.", costCents: 1800 };

    expect(
      readApprovalDecision({ approval: APPROVAL, action: edited, previousAction: ACTION }),
    ).toEqual({ approval: APPROVAL, action: edited, previousAction: ACTION });
    expect(readApprovalDecision({ approval: APPROVAL, action: edited })).toEqual({
      approval: APPROVAL,
      action: edited,
    });
  });

  it("rejects a decision that does not carry both an approval and an action", () => {
    expect(readApprovalDecision({ approval: APPROVAL })).toBeNull();
    expect(readApprovalDecision(null)).toBeNull();
  });
});

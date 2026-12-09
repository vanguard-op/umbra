import { describe, expect, it } from "vitest";

import {
  digestGroups,
  digestItemCount,
  digestItemHref,
  formatDigestBuiltAt,
  formatDigestDay,
  formatDigestPeriod,
  formatQuietEnd,
  isDigestEmptyDay,
  isStaleApproval,
  waitDuration,
  type DigestItemRecord,
  type DigestRecord,
} from "../../lib/digest";
import {
  digestHeaderLabels,
  digestRowFor,
  type ThreadDetail,
} from "../../app/(owner)/digest/format";
import type { components } from "../../lib/api/schema";

type ActionRecord = components["schemas"]["Action"];

const NOW = new Date("2026-12-09T20:00:00.000Z");

function digest(overrides: Partial<DigestRecord> = {}): DigestRecord {
  return {
    id: "digest-1",
    userId: "user-1",
    periodStart: "2026-12-08T18:00:00.000Z",
    periodEnd: "2026-12-09T18:00:00.000Z",
    generatedAt: "2026-12-09T18:02:00.000Z",
    state: "delivered",
    deliveredAt: "2026-12-09T18:03:00.000Z",
    items: [],
    counts: {
      resolvedThread: 0,
      executedAction: 0,
      pendingApproval: 0,
      unfinished: 0,
    },
    ...overrides,
  };
}

function item(overrides: Partial<DigestItemRecord> = {}): DigestItemRecord {
  return {
    id: "item-1",
    digestId: "digest-1",
    category: "executed_action",
    targetType: "action",
    targetId: "action-1",
    occurredAt: "2026-12-09T17:00:00.000Z",
    ...overrides,
  };
}

const action: ActionRecord = {
  id: "action-1",
  threadId: "thread-1",
  actorShadowId: "shadow-1",
  ownerUserId: "user-1",
  category: "purchase",
  targetService: "stripe",
  description: "Book the corner table for four.",
  parameters: { merchant: "The Corner Table", amountCents: 1_200, currency: "USD" },
  riskLevel: "medium",
  status: "executed",
  reversible: false,
  costCents: 1_200,
  versions: [],
  createdAt: "2026-12-09T16:00:00.000Z",
  executedAt: "2026-12-09T17:00:00.000Z",
};

const threadDetail: ThreadDetail = {
  thread: {
    id: "thread-1",
    kind: "shadow_shadow",
    status: "closed",
    pauseCauses: [],
    pausedByUserId: null,
    pausedAt: null,
    disclosureState: "labeled",
    createdAt: "2026-12-01T10:00:00.000Z",
    lastMessageAt: "2026-12-09T17:00:00.000Z",
  },
  participants: [],
  users: [
    { id: "user-1", displayName: "Dana Whitfield" },
    { id: "user-2", displayName: "Mira Chen" },
  ],
  shadows: [],
};

describe("digest grouping", () => {
  it("orders waiting approvals first and keeps the API's order inside a category", () => {
    const record = digest({
      items: [
        item({ id: "thread-old", category: "resolved_thread", targetType: "thread", targetId: "thread-9" }),
        item({ id: "approval-new", category: "pending_approval", targetId: "action-2" }),
        item({ id: "thread-new", category: "resolved_thread", targetType: "thread", targetId: "thread-1" }),
        item({ id: "approval-old", category: "pending_approval", targetId: "action-1" }),
        item({ id: "unfinished", category: "unfinished", targetId: "action-3" }),
      ],
      counts: {
        pendingApproval: 2,
        resolvedThread: 2,
        executedAction: 0,
        unfinished: 1,
      },
    });

    const groups = digestGroups(record);
    expect(groups.map((group) => group.category)).toEqual([
      "pending_approval",
      "resolved_thread",
      "unfinished",
    ]);
    expect(groups[0]?.items.map((entry) => entry.id)).toEqual([
      "approval-new",
      "approval-old",
    ]);
    expect(digestItemCount(record)).toBe(5);
  });

  it("falls back to the item list when a count is understated", () => {
    const record = digest({
      items: [item({ id: "a" }), item({ id: "b" })],
      counts: { pendingApproval: 0, resolvedThread: 0, executedAction: 0, unfinished: 0 },
    });

    expect(digestGroups(record)).toEqual([
      { category: "executed_action", count: 2, items: record.items },
    ]);
  });
});

describe("digest links and period", () => {
  it("opens a thread or action from the item's target type", () => {
    expect(digestItemHref(item({ targetType: "thread", targetId: "thread-1" }))).toBe(
      "/threads/thread-1",
    );
    expect(digestItemHref(item({ targetType: "action", targetId: "action-2" }))).toBe(
      "/activity/action-2",
    );
  });

  it("formats the period and built time in the owner's zone", () => {
    const record = digest();
    expect(formatDigestPeriod(record, "en-US", "UTC")).toBe(
      "Dec 8, 6:00 PM – Dec 9, 6:00 PM",
    );
    expect(formatDigestDay(record, "en-US", "UTC")).toBe("Dec 9, 2026");
    expect(formatDigestBuiltAt(record, "en-US", "UTC")).toBe("Dec 9, 6:02 PM");
    expect(digestHeaderLabels(record, "en-US", "UTC")).toEqual({
      period: "Dec 8, 6:00 PM – Dec 9, 6:00 PM",
      built: "Built Dec 9, 6:02 PM",
    });
  });

  it("reads the quiet-window end as a wall clock and rejects a bad value", () => {
    expect(formatQuietEnd("07:00", "en-US")).toBe("7:00 AM");
    expect(formatQuietEnd("23:30", "en-US")).toBe("11:30 PM");
    expect(formatQuietEnd(undefined, "en-US")).toBeNull();
    expect(formatQuietEnd("25:00", "en-US")).toBeNull();
    expect(formatQuietEnd("not-a-time", "en-US")).toBeNull();
  });
});

describe("empty day", () => {
  it("is empty after today's digest hour when the newest digest ends earlier", () => {
    const latest = digest({
      periodStart: "2026-12-07T18:00:00.000Z",
      periodEnd: "2026-12-08T18:00:00.000Z",
    });
    expect(isDigestEmptyDay(latest, NOW, "UTC", 18)).toBe(true);
  });

  it("is not empty before the digest hour or when today's digest exists", () => {
    expect(isDigestEmptyDay(digest(), new Date("2026-12-09T10:00:00.000Z"), "UTC", 18)).toBe(
      false,
    );
    expect(
      isDigestEmptyDay(
        digest({ periodEnd: "2026-12-09T20:00:00.000Z" }),
        NOW,
        "UTC",
        18,
      ),
    ).toBe(false);
  });
});

describe("waiting approvals", () => {
  it("measures the wait in minutes, hours, and days", () => {
    expect(waitDuration("2026-12-09T19:40:00.000Z", NOW)).toEqual({
      value: 20,
      unit: "minute",
    });
    expect(waitDuration("2026-12-09T16:00:00.000Z", NOW)).toEqual({
      value: 4,
      unit: "hour",
    });
    expect(waitDuration("2026-12-07T20:00:00.000Z", NOW)).toEqual({
      value: 2,
      unit: "day",
    });
  });

  it("marks an approval older than 24 hours as stale", () => {
    expect(isStaleApproval("2026-12-09T19:00:00.000Z", NOW)).toBe(false);
    expect(isStaleApproval("2026-12-08T19:00:00.000Z", NOW)).toBe(true);
  });
});

describe("digestRowFor", () => {
  it("projects an action's live service, result, and link", () => {
    const row = digestRowFor(
      item({ category: "pending_approval", targetType: "action", targetId: "action-1" }),
      { kind: "action", action },
      { viewerId: "user-1", now: NOW, locale: "en-US" },
    );

    expect(row.href).toBe("/activity/action-1");
    expect(row.headline).toBe("Book the corner table for four.");
    expect(row.detail).toBe("Stripe · Executed");
    expect(row.waitLabel).toBe("Waiting 3 hours");
    expect(row.stale).toBe(false);
  });

  it("projects the other participant of a thread", () => {
    const row = digestRowFor(
      item({ category: "resolved_thread", targetType: "thread", targetId: "thread-1" }),
      { kind: "thread", detail: threadDetail },
      { viewerId: "user-1", now: NOW, locale: "en-US" },
    );

    expect(row.href).toBe("/threads/thread-1");
    expect(row.headline).toBe("Mira Chen");
    expect(row.detail).toBe("Closed");
    expect(row.openLabel).toBe("Open conversation with Mira Chen. Closed.");
  });

  it("names the owner's own shadow when the thread has no other participant", () => {
    const ownerThread: ThreadDetail = {
      ...threadDetail,
      thread: { ...threadDetail.thread, kind: "owner_shadow" },
      users: [{ id: "user-1", displayName: "Dana Whitfield" }],
    };
    const row = digestRowFor(
      item({ category: "resolved_thread", targetType: "thread", targetId: "thread-1" }),
      { kind: "thread", detail: ownerThread },
      { viewerId: "user-1", now: NOW, locale: "en-US" },
    );

    expect(row.headline).toBe("Your shadow");
  });

  it("marks an item unavailable and gives it no link", () => {
    const row = digestRowFor(
      item(),
      { kind: "unavailable" },
      { viewerId: "user-1", now: NOW, locale: "en-US" },
    );

    expect(row.href).toBeNull();
    expect(row.unavailable).toBe(true);
    expect(row.headline).toBe("No longer available");
  });
});

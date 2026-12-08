import { describe, expect, it } from "vitest";

import {
  conversationThreads,
  formatRelative,
  pendingApprovals,
  recentThreads,
  threadRowFor,
} from "../../app/(owner)/home/format";
import { approvalItem, pendingDecision, threadItem } from "./fixtures";

const NOW = new Date("2026-12-05T12:00:00.000Z");

describe("formatRelative", () => {
  it("reads recent instants relative to now in both directions", () => {
    expect(formatRelative("2026-12-05T10:00:00.000Z", NOW, "en-US")).toBe("2 hours ago");
    expect(formatRelative("2026-12-05T15:00:00.000Z", NOW, "en-US")).toBe("in 3 hours");
  });

  it("falls back to a short date beyond a week and to the caller's label when invalid", () => {
    expect(formatRelative("2026-11-01T10:00:00.000Z", NOW, "en-US")).toBe("Nov 1");
    expect(formatRelative("not-a-date", NOW, "en-US", "No activity yet")).toBe(
      "No activity yet",
    );
  });
});

describe("screen selectors", () => {
  it("keeps only the last seven days of threads, newest first", () => {
    const recent = threadItem("recent", "2026-12-05T10:00:00.000Z");
    const older = threadItem("older", "2026-12-01T10:00:00.000Z");
    const outside = threadItem("outside", "2026-11-20T10:00:00.000Z");

    expect(recentThreads([older, outside, recent], NOW).map((item) => item.thread.id)).toEqual([
      "recent",
      "older",
    ]);
  });

  it("puts a waiting thread above a more recent one", () => {
    const quiet = threadItem("quiet", "2026-12-05T11:00:00.000Z");
    const waiting = threadItem("waiting", "2026-12-05T10:00:00.000Z", {
      waitingForOwner: true,
    });

    expect(conversationThreads([quiet, waiting]).map((item) => item.thread.id)).toEqual([
      "waiting",
      "quiet",
    ]);
  });

  it("drops expired approvals and orders the rest by expiry", () => {
    const late = approvalItem("late", "2026-12-06T12:00:00.000Z", "thread-1", "Later");
    const soon = approvalItem("soon", "2026-12-05T18:00:00.000Z", "thread-2", "Sooner");
    const expired = approvalItem("expired", "2026-12-05T09:00:00.000Z", "thread-3", "Gone");

    expect(pendingApprovals([late, expired, soon], NOW).map((item) => item.approval.id)).toEqual([
      "soon",
      "late",
    ]);
  });
});

describe("threadRowFor (Screen 7 → Thread row)", () => {
  it("leads a waiting row with the purchase decision and its category, cost, and expiry", () => {
    const item = threadItem("waiting", "2026-12-05T10:00:00.000Z", {
      pendingDecision: pendingDecision(
        "approval-1",
        "2026-12-05T18:00:00.000Z",
        "Book the corner table for four on Saturday.",
      ),
    });

    const row = threadRowFor(item, NOW, "en-US");

    expect(row.waiting).toBe(true);
    expect(row.statusLabel).toBe("Waiting on you");
    expect(row.decision).toEqual({
      description: "Book the corner table for four on Saturday.",
      categoryLabel: "Purchase",
      costLabel: "$12.00",
      expiresLabel: "Expires in 6 hours",
    });
    expect(row.ariaLabel).toBe(
      "Open conversation with Ravi Menon. Waiting on you. " +
        "Book the corner table for four on Saturday. " +
        "Purchase, $12.00, Expires in 6 hours.",
    );
  });

  it("names a scheduling decision without inventing a cost", () => {
    const item = threadItem("scheduling", "2026-12-05T10:00:00.000Z", {
      pendingDecision: pendingDecision(
        "approval-2",
        "2026-12-05T18:00:00.000Z",
        "Move the dentist appointment to Thursday.",
        { category: "scheduling", costCents: 0 },
      ),
    });

    const row = threadRowFor(item, NOW, "en-US");

    expect(row.waiting).toBe(true);
    expect(row.decision).toEqual({
      description: "Move the dentist appointment to Thursday.",
      categoryLabel: "Scheduling",
      costLabel: null,
      expiresLabel: "Expires in 6 hours",
    });
  });

  it("falls back to the latest message and time once the approval has lapsed", () => {
    const item = threadItem("lapsed", "2026-12-05T10:00:00.000Z", {
      waitingForOwner: true,
      pendingDecision: pendingDecision(
        "approval-3",
        "2026-12-05T09:00:00.000Z",
        "Book the corner table for four on Saturday.",
      ),
    });

    const row = threadRowFor(item, NOW, "en-US");

    expect(row.waiting).toBe(false);
    expect(row.decision).toBeNull();
    expect(row.statusLabel).toBe("In progress");
    expect(row.preview).toBe("Saturday at ten works for both of us.");
    expect(row.timeLabel).toBe("2 hours ago");
  });
});

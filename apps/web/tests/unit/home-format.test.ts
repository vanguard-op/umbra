import { describe, expect, it } from "vitest";

import {
  activeThreads,
  conversationThreads,
  formatRelative,
  pendingApprovals,
  proposedMemories,
  recentThreads,
  revokedCounterparts,
  shadowCardFor,
  threadRowFor,
} from "../../app/(owner)/home/format";
import { approvalItem, pendingDecision, threadItem } from "./fixtures";
import { shadowMemory } from "./settings-fixtures";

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

  it("keeps the owner-shadow conversation out of Home's active threads", () => {
    const friend = threadItem("friend", "2026-12-05T10:00:00.000Z");
    const ownShadow = threadItem("shadow", "2026-12-05T11:00:00.000Z", {
      kind: "owner_shadow",
    });

    expect(activeThreads([friend, ownShadow], NOW).map((item) => item.thread.id)).toEqual([
      "friend",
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

  it("names the pausing owner in a paused row", () => {
    const item = threadItem("paused", "2026-12-05T10:00:00.000Z", {
      status: "paused",
      pauseCauses: ["owner"],
      pausedByUserId: "user-paused",
    });

    const row = threadRowFor(item, NOW, "en-US", "me");

    expect(row.status).toBe("paused");
    expect(row.statusLabel).toBe("Paused by Ravi Menon");
    expect(row.ariaLabel).toContain("Paused by Ravi Menon");
  });

  it("reads the viewer's own pause as theirs and keeps every cause in the row", () => {
    const mine = threadItem("paused-by-me", "2026-12-05T10:00:00.000Z", {
      status: "paused",
      pauseCauses: ["owner"],
      pausedByUserId: "me",
    });
    const mixed = threadItem("mixed", "2026-12-05T10:00:00.000Z", {
      status: "paused",
      pauseCauses: ["owner", "safety"],
      pausedByUserId: "user-mixed",
    });
    const provider = threadItem("provider", "2026-12-05T10:00:00.000Z", {
      status: "paused",
      pauseCauses: ["provider"],
    });

    expect(threadRowFor(mine, NOW, "en-US", "me").statusLabel).toBe("Paused by you");
    expect(threadRowFor(mixed, NOW, "en-US", "me").statusLabel).toBe(
      "Paused by Ravi Menon · Safety review",
    );
    expect(threadRowFor(provider, NOW, "en-US", "me").statusLabel).toBe(
      "Replies on hold",
    );
  });

  it("reads a revoked friendship as a closed row with no pending decision (Screen 7 → Ended)", () => {
    const item = threadItem("ended", "2026-12-05T10:00:00.000Z", {
      waitingForOwner: true,
      pendingDecision: pendingDecision(
        "approval-4",
        "2026-12-05T18:00:00.000Z",
        "Book the corner table for four on Saturday.",
      ),
    });

    const row = threadRowFor(item, NOW, "en-US", "me", { ended: true });

    expect(row.status).toBe("closed");
    expect(row.statusLabel).toBe("Closed");
    expect(row.waiting).toBe(false);
    expect(row.decision).toBeNull();
    expect(row.preview).toBe("Saturday at ten works for both of us.");
    expect(row.ariaLabel).toBe("Open conversation with Ravi Menon. Closed.");
  });

  it("marks only the counterparts whose latest friendship was revoked", () => {
    const revoked = revokedCounterparts([
      {
        friendship: { status: "revoked" },
        counterpart: { id: "mira" },
      },
      {
        friendship: { status: "accepted" },
        counterpart: { id: "sam" },
      },
      // An older revoked row for a re-friended person never wins over the latest relation.
      {
        friendship: { status: "revoked" },
        counterpart: { id: "sam" },
      },
    ]);

    expect([...revoked]).toEqual(["mira"]);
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

describe("the owner-shadow conversation row (Screen 7 → Thread row, Owner shadow)", () => {
  it("names the shadow and keeps the latest message and time", () => {
    const item = {
      ...threadItem("shadow", "2026-12-05T10:00:00.000Z", { kind: "owner_shadow" }),
      counterpart: undefined,
    };

    const row = threadRowFor(item, NOW, "en-US");

    expect(row.name).toBe("Your shadow");
    expect(row.preview).toBe("Saturday at ten works for both of us.");
    expect(row.timeLabel).toBe("2 hours ago");
    expect(row.decision).toBeNull();
    expect(row.href).toBe("/threads/shadow");
  });
});

describe("the Your shadow card (Screen 6 → Your shadow card)", () => {
  it("recommends a start when there is no owner-shadow conversation", () => {
    const card = shadowCardFor({
      shadowName: "Umbra",
      thread: undefined,
      proposals: [],
    });

    expect(card).toEqual({ shadowName: "Umbra", threadHref: null, proposal: null });
  });

  it("opens the conversation when nothing waits", () => {
    const card = shadowCardFor({
      shadowName: "Umbra",
      thread: { thread: { id: "thread-shadow" } },
      proposals: [],
    });

    expect(card.threadHref).toBe("/threads/thread-shadow?focus=intent");
    expect(card.proposal).toBeNull();
  });

  it("names the waiting proposal and anchors it in the conversation", () => {
    const proposal = shadowMemory("memory-1", "Does not take meetings before ten.", {
      status: "proposed",
      kind: "preference",
      sourceThreadId: "thread-shadow",
      sourceMessageId: "message-1",
    });

    const card = shadowCardFor({
      shadowName: "Umbra",
      thread: { thread: { id: "thread-shadow" } },
      proposals: proposedMemories([proposal]),
    });

    expect(card.proposal).toEqual({
      id: "memory-1",
      kindLabel: "Preference",
      statement: "Does not take meetings before ten.",
      href: "/threads/thread-shadow#memory-proposal-memory-1",
    });
  });
});

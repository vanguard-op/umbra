import { describe, expect, it } from "vitest";

import {
  conversationThreads,
  formatRelative,
  pendingApprovals,
  recentThreads,
} from "../../app/(owner)/home/format";
import { approvalItem, threadItem } from "./fixtures";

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

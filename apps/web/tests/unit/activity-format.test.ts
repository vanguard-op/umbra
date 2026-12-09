import { describe, expect, it } from "vitest";

import {
  actionListQuery,
  activityHref,
  actionRowFor,
  approvalStatusLabel,
  approvalStatusTone,
  isRangeApplied,
  parseCategory,
  parseRange,
  parseSort,
  parseStatusFilter,
  rangeBounds,
  rangeDescription,
  sortActions,
  sortApprovals,
  statusLabel,
  statusTone,
} from "../../app/(owner)/activity/format";
import { actionRecord, approvalRecord } from "./activity-fixtures";

describe("action log filters (Screen 15)", () => {
  it("parses friendly filters and falls back to the full log", () => {
    expect(parseStatusFilter("waiting")).toBe("waiting");
    expect(parseStatusFilter("nonsense")).toBe("all");
    expect(parseCategory("purchase")).toBe("purchase");
    expect(parseCategory("nonsense")).toBeNull();
    expect(parseSort("oldest")).toBe("oldest");
    expect(parseSort(undefined)).toBe("newest");
  });

  it("builds shareable URLs that preserve the other filters", () => {
    expect(activityHref({})).toBe("/activity");
    expect(
      activityHref({ status: "executed", category: "purchase", sort: "oldest" }),
    ).toBe("/activity?status=executed&category=purchase&sort=oldest");
    expect(activityHref({ status: "all", sort: "newest" })).toBe("/activity");
    expect(
      activityHref({ category: "purchase", cursor: "abc" }),
    ).toBe("/activity?category=purchase&cursor=abc");
  });
});

describe("action log date range (Screen 15, FEAT-008)", () => {
  it("reads a preset or a custom range from the URL and falls back to all time", () => {
    expect(parseRange(undefined, undefined, undefined)).toEqual({
      preset: "all",
      from: null,
      to: null,
    });
    expect(parseRange("today", undefined, undefined)).toEqual({
      preset: "today",
      from: null,
      to: null,
    });
    expect(parseRange("30d", undefined, undefined)).toEqual({
      preset: "30d",
      from: null,
      to: null,
    });
    expect(parseRange("custom", "2026-12-01", "2026-12-06")).toEqual({
      preset: "custom",
      from: "2026-12-01",
      to: "2026-12-06",
    });
    // A hand-edited URL that carries dates without the preset is still a custom range.
    expect(parseRange(undefined, "2026-12-01", undefined)).toEqual({
      preset: "custom",
      from: "2026-12-01",
      to: null,
    });
    // An impossible date is dropped rather than sent upstream, and the chosen range stays custom.
    expect(parseRange("custom", "2026-02-30", undefined)).toEqual({
      preset: "custom",
      from: null,
      to: null,
    });
    expect(rangeBounds(parseRange("custom", undefined, undefined), new Date(), "Etc/UTC")).toBeNull();

    // Only a range that bounds something counts as an applied filter.
    expect(isRangeApplied(parseRange("7d", undefined, undefined))).toBe(true);
    expect(isRangeApplied(parseRange("custom", undefined, undefined))).toBe(false);
    expect(isRangeApplied(parseRange("custom", "2026-12-01", undefined))).toBe(true);
    expect(isRangeApplied(parseRange(undefined, undefined, undefined))).toBe(false);
  });

  it("keeps the applied range in shareable URLs", () => {
    expect(activityHref({ range: { preset: "7d", from: null, to: null } })).toBe(
      "/activity?range=7d",
    );
    expect(
      activityHref({
        status: "failed",
        range: { preset: "custom", from: "2026-12-01", to: "2026-12-06" },
      }),
    ).toBe("/activity?status=failed&range=custom&from=2026-12-01&to=2026-12-06");
    expect(
      activityHref({ range: { preset: "all", from: null, to: null }, q: "taxi" }),
    ).toBe("/activity?q=taxi");
  });

  it("resolves presets to calendar days in the owner's zone", () => {
    // 10:00 in New York on 6 December 2026 (EST, UTC-5), so the owner's day is not the UTC day.
    const now = new Date("2026-12-06T15:00:00.000Z");

    expect(rangeBounds({ preset: "today", from: null, to: null }, now, "America/New_York")).toEqual(
      {
        from: "2026-12-06T05:00:00.000Z",
        to: "2026-12-07T04:59:59.999Z",
      },
    );
    expect(
      rangeBounds({ preset: "7d", from: null, to: null }, now, "America/New_York"),
    ).toEqual({
      from: "2026-11-30T05:00:00.000Z",
      to: "2026-12-07T04:59:59.999Z",
    });
    expect(
      rangeBounds({ preset: "30d", from: null, to: null }, now, "America/New_York"),
    ).toEqual({
      from: "2026-11-07T05:00:00.000Z",
      to: "2026-12-07T04:59:59.999Z",
    });
    expect(rangeBounds({ preset: "30d", from: null, to: null }, now, "Etc/UTC")).toEqual({
      from: "2026-11-07T00:00:00.000Z",
      to: "2026-12-06T23:59:59.999Z",
    });
    expect(rangeBounds({ preset: "all", from: null, to: null }, now, "Etc/UTC")).toBeNull();
  });

  it("bounds a custom range to the whole start and end day", () => {
    const now = new Date("2026-12-06T15:00:00.000Z");

    expect(
      rangeBounds(
        { preset: "custom", from: "2026-12-01", to: "2026-12-01" },
        now,
        "Etc/UTC",
      ),
    ).toEqual({
      from: "2026-12-01T00:00:00.000Z",
      to: "2026-12-01T23:59:59.999Z",
    });
    expect(
      rangeBounds({ preset: "custom", from: "2026-12-01", to: null }, now, "Etc/UTC"),
    ).toEqual({ from: "2026-12-01T00:00:00.000Z" });
    expect(
      rangeBounds({ preset: "custom", from: null, to: "2026-12-01" }, now, "Etc/UTC"),
    ).toEqual({ to: "2026-12-01T23:59:59.999Z" });
  });

  it("sends the range to the gateway with the status and category", () => {
    const now = new Date("2026-12-06T15:00:00.000Z");

    expect(
      actionListQuery(
        {
          statusFilter: "failed",
          category: "purchase",
          range: { preset: "7d", from: null, to: null },
        },
        { now, timeZone: "America/New_York" },
      ),
    ).toEqual({
      limit: 50,
      status: ["failed", "cancelled"],
      category: "purchase",
      from: "2026-11-30T05:00:00.000Z",
      to: "2026-12-07T04:59:59.999Z",
    });

    expect(
      actionListQuery(
        {
          statusFilter: "all",
          category: null,
          range: { preset: "custom", from: "2026-12-01", to: "2026-12-06" },
        },
        { now, timeZone: "Etc/UTC", cursor: "cursor-1" },
      ),
    ).toEqual({
      limit: 50,
      cursor: "cursor-1",
      from: "2026-12-01T00:00:00.000Z",
      to: "2026-12-06T23:59:59.999Z",
    });

    // No range means no date bound at all, so the gateway sees the unfiltered log.
    expect(
      actionListQuery(
        {
          statusFilter: "all",
          category: null,
          range: { preset: "all", from: null, to: null },
        },
        { now, timeZone: "Etc/UTC", cursor: null },
      ),
    ).toEqual({ limit: 50 });
  });

  it("falls back to UTC when the stored zone is unknown", () => {
    const now = new Date("2026-12-06T15:00:00.000Z");
    expect(rangeBounds({ preset: "today", from: null, to: null }, now, "Not/AZone")).toEqual({
      from: "2026-12-06T00:00:00.000Z",
      to: "2026-12-06T23:59:59.999Z",
    });
  });

  it("names the applied range for the no-match state", () => {
    expect(rangeDescription({ preset: "all", from: null, to: null }, "en-US")).toBeNull();
    expect(rangeDescription({ preset: "today", from: null, to: null }, "en-US")).toBe("today");
    expect(rangeDescription({ preset: "7d", from: null, to: null }, "en-US")).toBe(
      "in the last 7 days",
    );
    expect(
      rangeDescription({ preset: "custom", from: "2026-12-01", to: "2026-12-06" }, "en-US"),
    ).toBe("between Dec 1, 2026 and Dec 6, 2026");
    expect(rangeDescription({ preset: "custom", from: "2026-12-01", to: null }, "en-US")).toBe(
      "from Dec 1, 2026 onward",
    );
    expect(rangeDescription({ preset: "custom", from: null, to: "2026-12-06" }, "en-US")).toBe(
      "up to Dec 6, 2026",
    );
  });
});

describe("action ordering and presentation (Screens 15 and 16)", () => {
  it("orders by the time the action last changed", () => {
    const older = actionRecord({
      id: "older",
      executedAt: "2026-12-06T08:00:00.000Z",
    });
    const newer = actionRecord({
      id: "newer",
      executedAt: "2026-12-06T10:00:00.000Z",
    });

    expect(sortActions([older, newer], "newest").map((action) => action.id)).toEqual([
      "newer",
      "older",
    ]);
    expect(sortActions([older, newer], "oldest").map((action) => action.id)).toEqual([
      "older",
      "newer",
    ]);
  });

  it("projects status, risk, category, cost, and time for a row", () => {
    const row = actionRowFor(actionRecord(), "en-US", "Etc/UTC");

    expect(row.href).toBe("/activity/action-1");
    expect(row.statusLabel).toBe("Executed");
    expect(row.statusTone).toBe("success");
    expect(row.categoryLabel).toBe("Purchase");
    expect(row.serviceLabel).toBe("Email");
    expect(row.riskLabel).toBe("Needs your check");
    expect(row.costLabel).toBe("$12.00");
    expect(row.timeLabel).not.toBe("");
  });

  it("labels every status with a tone that does not rely on colour alone", () => {
    expect(statusLabel("proposed")).toBe("Pending");
    expect(statusTone("failed")).toBe("danger");
    expect(statusTone("undone")).toBe("neutral");
  });

  it("orders approvals newest decision first", () => {
    const first = approvalRecord({
      id: "first",
      decidedAt: "2026-12-05T08:00:00.000Z",
    });
    const second = approvalRecord({
      id: "second",
      decidedAt: "2026-12-06T08:00:00.000Z",
    });

    expect(sortApprovals([first, second]).map((item) => item.id)).toEqual([
      "second",
      "first",
    ]);
    expect(approvalStatusLabel("expired")).toBe("Expired");
    expect(approvalStatusTone("denied")).toBe("danger");
  });
});

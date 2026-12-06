import { describe, expect, it } from "vitest";

import {
  activityHref,
  actionRowFor,
  approvalStatusLabel,
  approvalStatusTone,
  parseCategory,
  parseSort,
  parseStatusFilter,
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

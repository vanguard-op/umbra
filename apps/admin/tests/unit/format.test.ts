import { describe, expect, it } from "vitest";

import {
  formatAge,
  formatSeverity,
  formatUtc,
  holdCategoryLabel,
  messageStatusLabel,
  reportCategoryLabel,
  reportStatusLabel,
  senderTypeLabel,
} from "../../lib/format";

describe("case presentation format (Screen 21)", () => {
  it("computes case age from the server time", () => {
    const now = new Date("2026-12-05T12:00:00.000Z");
    expect(formatAge("2026-12-05T11:48:00.000Z", now)).toBe("12m");
    expect(formatAge("2026-12-05T08:55:00.000Z", now)).toBe("3h 05m");
    expect(formatAge("2026-12-03T08:00:00.000Z", now)).toBe("2d 4h");
    expect(formatAge("not-a-date", now)).toBe("—");
  });

  it("renders times in UTC with a suffix", () => {
    expect(formatUtc("2026-12-05T09:00:00.000Z")).toMatch(/UTC$/);
    expect(formatUtc("not-a-date")).toBe("—");
  });

  it("renders an unclassified hold without inventing a score", () => {
    expect(formatSeverity(null)).toBe("No score");
    expect(formatSeverity(0.87)).toBe("0.87");
  });

  it("maps entity enumerations to staff labels", () => {
    expect(reportCategoryLabel("harassment")).toBe("Harassment");
    expect(reportCategoryLabel("safety")).toBe("Safety");
    expect(reportStatusLabel("resolved")).toBe("Resolved");
    expect(holdCategoryLabel("unclassified")).toBe("Unclassified");
    expect(messageStatusLabel("held")).toBe("Held for review");
    expect(senderTypeLabel("shadow")).toBe("Shadow");
  });
});

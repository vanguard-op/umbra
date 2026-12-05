import { describe, expect, it } from "vitest";

import {
  REASON_MAX_LENGTH,
  isHoldDecisionStatus,
  isResolutionStatus,
  normaliseReason,
} from "../../lib/enforcement";
import { enforcementFailureCopy } from "../../lib/enforcement-copy";

describe("privileged-write reason rule (C-002; FEAT-011, FEAT-014)", () => {
  it("requires a non-empty reason after trimming", () => {
    expect(normaliseReason("")).toBeNull();
    expect(normaliseReason("   ")).toBeNull();
    expect(normaliseReason("\n\t")).toBeNull();
  });

  it("returns the trimmed reason within the contract bound", () => {
    expect(normaliseReason("  Cleared after reviewing the thread  ")).toBe(
      "Cleared after reviewing the thread",
    );
    expect(normaliseReason("x".repeat(REASON_MAX_LENGTH))).toHaveLength(REASON_MAX_LENGTH);
    expect(normaliseReason("x".repeat(REASON_MAX_LENGTH + 1))).toBeNull();
  });

  it("accepts only the statuses each write declares", () => {
    expect(isResolutionStatus("resolved")).toBe(true);
    expect(isResolutionStatus("dismissed")).toBe(true);
    expect(isResolutionStatus("open")).toBe(false);
    expect(isHoldDecisionStatus("cleared")).toBe(true);
    expect(isHoldDecisionStatus("blocked")).toBe(true);
    expect(isHoldDecisionStatus("held")).toBe(false);
  });

  it("states a conflict and an audit outage distinctly", () => {
    expect(enforcementFailureCopy("conflict")).toMatch(/already decided/i);
    expect(enforcementFailureCopy("unavailable")).toMatch(/audit store/i);
    expect(enforcementFailureCopy("forbidden")).toMatch(/role/i);
  });
});

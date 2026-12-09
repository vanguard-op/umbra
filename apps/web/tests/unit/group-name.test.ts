import { describe, expect, it } from "vitest";

import {
  GROUP_NAME_MAX_LENGTH,
  groupNameIssue,
  normalizeGroupName,
} from "../../app/(owner)/friends/group-name";

describe("group name rules (FEAT-005, Screen 25)", () => {
  it("trims the label before it is stored", () => {
    expect(normalizeGroupName("  Neighbors  ")).toBe("Neighbors");
  });

  it("rejects an empty or whitespace-only name", () => {
    expect(groupNameIssue("", [])).toEqual({ kind: "empty" });
    expect(groupNameIssue("   ", [])).toEqual({ kind: "empty" });
  });

  it("accepts 60 characters and rejects 61", () => {
    expect(groupNameIssue("x".repeat(GROUP_NAME_MAX_LENGTH), [])).toBeNull();
    expect(groupNameIssue("x".repeat(GROUP_NAME_MAX_LENGTH + 1), [])).toEqual({
      kind: "too_long",
    });
  });

  it("rejects a name another group already has, ignoring case and space", () => {
    expect(
      groupNameIssue("  neighbors ", [{ id: "group-1", name: "Neighbors" }]),
    ).toEqual({ kind: "duplicate", name: "Neighbors" });
  });

  it("lets a rename keep the group's own name", () => {
    expect(
      groupNameIssue("Neighbors", [{ id: "group-1", name: "Neighbors" }], "group-1"),
    ).toBeNull();
  });
});

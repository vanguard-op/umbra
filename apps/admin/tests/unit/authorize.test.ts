import { describe, expect, it } from "vitest";

import { can, capabilitiesFor, roleLabel } from "../../lib/server/authorize";

describe("staff role capabilities (C-002; FEAT-014)", () => {
  it("lets Support read a case but not enforce", () => {
    expect(can("support", "read_case")).toBe(true);
    expect(can("support", "resolve_case")).toBe(false);
    expect(can("support", "decide_hold")).toBe(false);
  });

  it("lets both Trust and Safety roles read and enforce", () => {
    for (const role of ["trust_safety", "trust_safety_lead"] as const) {
      expect(can(role, "read_case")).toBe(true);
      expect(can(role, "resolve_case")).toBe(true);
      expect(can(role, "decide_hold")).toBe(true);
    }
  });

  it("exposes the capability set rather than a role comparison to components", () => {
    expect(capabilitiesFor("support")).toEqual(["read_case"]);
  });

  it("labels each role for the staff banner", () => {
    expect(roleLabel("support")).toBe("Support");
    expect(roleLabel("trust_safety")).toBe("Trust & Safety Analyst");
    expect(roleLabel("trust_safety_lead")).toBe("Trust & Safety Lead");
  });
});

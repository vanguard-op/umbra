/**
 * The single role-to-capability table for the console (C-002; FEAT-014).
 *
 * A component asks `can(role, capability)`; it never compares a role string.
 * The gateway remains authoritative: every capability here is re-checked by the
 * admin API from the bearer token, so this table only controls what the console
 * draws.
 */
import type { StaffRole } from "./session-cookie";

export type Capability =
  | "read_case"
  | "resolve_case"
  | "decide_hold";

const CAPABILITIES: Readonly<Record<StaffRole, readonly Capability[]>> = {
  support: ["read_case"],
  trust_safety: ["read_case", "resolve_case", "decide_hold"],
  trust_safety_lead: ["read_case", "resolve_case", "decide_hold"],
};

export function capabilitiesFor(role: StaffRole): readonly Capability[] {
  return CAPABILITIES[role];
}

export function can(role: StaffRole, capability: Capability): boolean {
  return CAPABILITIES[role].includes(capability);
}

export function roleLabel(role: StaffRole): string {
  switch (role) {
    case "support":
      return "Support";
    case "trust_safety":
      return "Trust & Safety Analyst";
    case "trust_safety_lead":
      return "Trust & Safety Lead";
  }
}

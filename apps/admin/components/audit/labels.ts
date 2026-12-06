import type { AuditActorRole, AuditTargetType } from "../../lib/server/admin-api";

const ACTOR_ROLE: Readonly<Record<AuditActorRole, string>> = {
  user: "Account holder",
  support: "Support",
  trust_safety: "Trust & Safety Analyst",
  trust_safety_lead: "Trust & Safety Lead",
  system: "System",
};

const TARGET_TYPE: Readonly<Record<AuditTargetType, string>> = {
  user: "Account",
  shadow: "Shadow",
  thread: "Thread",
  message: "Message",
  action: "Action",
  report: "Report",
};

export const AUDIT_ACTOR_ROLES: readonly AuditActorRole[] = [
  "user",
  "support",
  "trust_safety",
  "trust_safety_lead",
  "system",
];

export const AUDIT_TARGET_TYPES: readonly AuditTargetType[] = [
  "user",
  "shadow",
  "thread",
  "message",
  "action",
  "report",
];

/** Actions an enforcement role performs, used only to pick the visual lead. */
const ENFORCEMENT_ACTOR_ROLES: ReadonlySet<AuditActorRole> = new Set([
  "trust_safety",
  "trust_safety_lead",
]);

export function actorRoleLabel(role: AuditActorRole): string {
  return ACTOR_ROLE[role];
}

export function targetTypeLabel(type: AuditTargetType): string {
  return TARGET_TYPE[type];
}

/** A stable, readable label for an open action name; the raw value stays visible. */
export function actionLabel(action: string): string {
  if (action.length === 0) return "Unknown action";
  const spaced = action.replace(/[_-]+/gu, " ").trim();
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function isEnforcementEvent(role: AuditActorRole): boolean {
  return ENFORCEMENT_ACTOR_ROLES.has(role);
}

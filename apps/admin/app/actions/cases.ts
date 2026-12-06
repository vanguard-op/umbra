"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import {
  isHoldDecisionStatus,
  isResolutionStatus,
  normaliseReason,
  type EnforcementFailureCode,
  type EnforcementOutcome,
} from "../../lib/enforcement";
import {
  decideMessageHold,
  resolveAdminReport,
  suspendShadow,
  suspendUser,
  warnUser,
  type ApiFailure,
} from "../../lib/server/admin-api";
import { can } from "../../lib/server/authorize";
import { sessionForAction } from "../../lib/server/action-session";
import { adminSignInPathFor } from "../../lib/server/return-path";

function mapFailure(failure: ApiFailure): EnforcementOutcome {
  let code: EnforcementFailureCode;
  switch (failure.code) {
    case "forbidden":
      code = "forbidden";
      break;
    case "conflict":
      code = "conflict";
      break;
    case "not_found":
      code = "not_found";
      break;
    case "unavailable":
      code = "unavailable";
      break;
    case "network":
      code = "network";
      break;
    default:
      code = "failed";
  }
  return { ok: false, code };
}

/** Re-authenticates away from the action; the in-flight write is discarded. */
function expireSession(caseId: string): never {
  redirect(adminSignInPathFor(`/admin/reports/${caseId}`, "", true));
}

/**
 * Resolves or dismisses a case with a reason (Screen 21; FEAT-014).
 *
 * The actor, role, and scope are re-derived from the session; any role, actor,
 * or scope in the submitted form is ignored. The admin API validates the reason
 * again and writes the append-only audit entry before the mutation commits.
 */
export async function resolveCaseAction(input: {
  caseId: string;
  status: string;
  reason: string;
}): Promise<EnforcementOutcome> {
  const session = await sessionForAction();
  if (session === null) expireSession(input.caseId);
  if (!can(session.user.role, "resolve_case")) {
    return { ok: false, code: "forbidden" };
  }
  if (!isResolutionStatus(input.status)) {
    return { ok: false, code: "failed" };
  }
  const reason = normaliseReason(input.reason);
  if (reason === null) {
    return {
      ok: false,
      code: input.reason.trim().length > 500 ? "reason_too_long" : "reason_required",
    };
  }

  const result = await resolveAdminReport(session.accessToken, input.caseId, {
    status: input.status,
    reason,
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") expireSession(input.caseId);
    return mapFailure(result.failure);
  }

  revalidatePath(`/admin/reports/${input.caseId}`);
  revalidatePath("/admin/audit");
  return { ok: true };
}

/**
 * Clears or blocks a safety hold by its identifier with a reason (Screen 21;
 * FEAT-011). The held message is the target; the API records the reviewer and
 * time on the MessageHold and writes the audit entry in the same transaction.
 */
export async function decideHoldAction(input: {
  caseId: string;
  holdId: string;
  status: string;
  reason: string;
}): Promise<EnforcementOutcome> {
  const session = await sessionForAction();
  if (session === null) expireSession(input.caseId);
  if (!can(session.user.role, "decide_hold")) {
    return { ok: false, code: "forbidden" };
  }
  if (!isHoldDecisionStatus(input.status)) {
    return { ok: false, code: "failed" };
  }
  const reason = normaliseReason(input.reason);
  if (reason === null) {
    return {
      ok: false,
      code: input.reason.trim().length > 500 ? "reason_too_long" : "reason_required",
    };
  }

  const result = await decideMessageHold(session.accessToken, input.holdId, {
    status: input.status,
    reason,
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") expireSession(input.caseId);
    return mapFailure(result.failure);
  }

  revalidatePath(`/admin/reports/${input.caseId}`);
  revalidatePath("/admin/audit");
  return { ok: true };
}

function reasonFailure(reason: string): EnforcementOutcome | null {
  if (normaliseReason(reason) !== null) return null;
  return {
    ok: false,
    code: reason.trim().length > 500 ? "reason_too_long" : "reason_required",
  };
}

/**
 * Stops a shadow from sending or acting (Screen 21; FEAT-014).
 *
 * The target and reason are validated again on the server, the admin API writes
 * the append-only audit entry before the suspension commits, and a failed audit
 * write returns the blocked state.
 */
export async function suspendShadowAction(input: {
  caseId: string;
  shadowId: string;
  reason: string;
}): Promise<EnforcementOutcome> {
  const session = await sessionForAction();
  if (session === null) expireSession(input.caseId);
  if (!can(session.user.role, "resolve_case")) {
    return { ok: false, code: "forbidden" };
  }
  if (input.shadowId.trim().length === 0) return { ok: false, code: "failed" };
  const reason = normaliseReason(input.reason);
  const refused = reasonFailure(input.reason);
  if (reason === null || refused !== null) {
    return refused ?? { ok: false, code: "reason_required" };
  }

  const result = await suspendShadow(session.accessToken, input.shadowId, {
    reason,
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") expireSession(input.caseId);
    return mapFailure(result.failure);
  }

  revalidatePath(`/admin/reports/${input.caseId}`);
  revalidatePath("/admin/audit");
  return { ok: true };
}

/** Suspends an owner account (Screen 21; FEAT-014), reason-first and audited. */
export async function suspendAccountAction(input: {
  caseId: string;
  userId: string;
  reason: string;
}): Promise<EnforcementOutcome> {
  const session = await sessionForAction();
  if (session === null) expireSession(input.caseId);
  if (!can(session.user.role, "resolve_case")) {
    return { ok: false, code: "forbidden" };
  }
  if (input.userId.trim().length === 0) return { ok: false, code: "failed" };
  const reason = normaliseReason(input.reason);
  const refused = reasonFailure(input.reason);
  if (reason === null || refused !== null) {
    return refused ?? { ok: false, code: "reason_required" };
  }

  const result = await suspendUser(session.accessToken, input.userId, {
    reason,
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") expireSession(input.caseId);
    return mapFailure(result.failure);
  }

  revalidatePath(`/admin/reports/${input.caseId}`);
  revalidatePath("/admin/audit");
  return { ok: true };
}

/**
 * Records an audited warning on an account (Screen 21; FEAT-014). No warning
 * entity exists: the returned AuditEvent is the only stored record.
 */
export async function warnAccountAction(input: {
  caseId: string;
  userId: string;
  reason: string;
}): Promise<EnforcementOutcome> {
  const session = await sessionForAction();
  if (session === null) expireSession(input.caseId);
  if (!can(session.user.role, "resolve_case")) {
    return { ok: false, code: "forbidden" };
  }
  if (input.userId.trim().length === 0) return { ok: false, code: "failed" };
  const reason = normaliseReason(input.reason);
  const refused = reasonFailure(input.reason);
  if (reason === null || refused !== null) {
    return refused ?? { ok: false, code: "reason_required" };
  }

  const result = await warnUser(session.accessToken, input.userId, { reason });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") expireSession(input.caseId);
    return mapFailure(result.failure);
  }

  revalidatePath(`/admin/reports/${input.caseId}`);
  revalidatePath("/admin/audit");
  return { ok: true };
}

"use server";

import { redirect } from "next/navigation";

import type { AuditExportOutcome } from "../../components/audit/actions";
import { sanitiseAuditExportQuery } from "../../components/audit/params";
import {
  exportAuditEvents,
  type ApiFailure,
  type AuditExportQuery,
} from "../../lib/server/admin-api";
import { can } from "../../lib/server/authorize";
import { sessionForAction } from "../../lib/server/action-session";
import { adminSignInPathFor } from "../../lib/server/return-path";

function mapFailure(failure: ApiFailure): AuditExportOutcome {
  switch (failure.code) {
    case "forbidden":
      return { ok: false, code: "forbidden" };
    case "unauthenticated":
      return { ok: false, code: "unauthenticated" };
    case "unavailable":
      return { ok: false, code: "unavailable" };
    case "network":
      return { ok: false, code: "network" };
    case "rate_limited":
      return { ok: false, code: "rate_limited" };
    default:
      return { ok: false, code: "failed" };
  }
}

/**
 * Exports the filtered audit range (Screen 22; C-002 `exportAuditEvents`).
 *
 * The actor and role come from the session, never from the submitted query.
 * Support can read the log but not export it, so the capability is re-checked
 * here even though the control is omitted for that role.
 */
export async function exportAuditAction(
  input: AuditExportQuery,
): Promise<AuditExportOutcome> {
  const session = await sessionForAction();
  if (session === null) {
    redirect(adminSignInPathFor("/admin/audit", "", true));
  }
  if (!can(session.user.role, "read_case")) {
    return { ok: false, code: "forbidden" };
  }
  if (!can(session.user.role, "resolve_case")) {
    return { ok: false, code: "forbidden" };
  }

  if (typeof input !== "object" || input === null) {
    return { ok: false, code: "failed" };
  }
  const query = sanitiseAuditExportQuery(input);
  if (query === null) return { ok: false, code: "failed" };

  const result = await exportAuditEvents(session.accessToken, query);
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") {
      redirect(adminSignInPathFor("/admin/audit", "", true));
    }
    return mapFailure(result.failure);
  }
  return { ok: true, data: result.data };
}

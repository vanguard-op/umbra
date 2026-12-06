import type {
  AuditExport,
  AuditExportQuery,
} from "../../lib/server/admin-api";

export type AuditExportFailureCode =
  | "forbidden"
  | "unauthenticated"
  | "unavailable"
  | "network"
  | "rate_limited"
  | "failed";

export type AuditExportOutcome =
  | { ok: true; data: AuditExport }
  | { ok: false; code: AuditExportFailureCode };

/** A server action reference passed from the audit page to its client leaf. */
export type AuditExportAction = (
  query: AuditExportQuery,
) => Promise<AuditExportOutcome>;

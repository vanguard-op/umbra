import type {
  AuditActorRole,
  AuditExportQuery,
  AuditTargetType,
} from "../../lib/server/admin-api";
import { AUDIT_ACTOR_ROLES, AUDIT_TARGET_TYPES } from "./labels";

export interface AuditFiltersState {
  actorRole: AuditActorRole | "all";
  action: string;
  targetType: AuditTargetType | "all";
  from: string;
  to: string;
}

export const DEFAULT_AUDIT_FILTERS: AuditFiltersState = {
  actorRole: "all",
  action: "",
  targetType: "all",
  from: "",
  to: "",
};

type RawSearchParams = Record<string, string | string[] | undefined>;

const DATE_INPUT = /^\d{4}-\d{2}-\d{2}$/u;
const DATE_TIME =
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z$/u;

function firstValue(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function isActorRole(value: string): value is AuditActorRole {
  return (AUDIT_ACTOR_ROLES as readonly string[]).includes(value);
}

function isTargetType(value: string): value is AuditTargetType {
  return (AUDIT_TARGET_TYPES as readonly string[]).includes(value);
}

function isDateInput(value: string): boolean {
  return DATE_INPUT.test(value) && Number.isFinite(Date.parse(`${value}T00:00:00Z`));
}

function isDateTime(value: string): boolean {
  return DATE_TIME.test(value) && Number.isFinite(Date.parse(value));
}

export function parseAuditFilters(params: RawSearchParams): AuditFiltersState {
  const actorRole = firstValue(params.actorRole);
  const targetType = firstValue(params.targetType);
  const from = firstValue(params.from);
  const to = firstValue(params.to);
  const action = firstValue(params.action);
  return {
    actorRole:
      actorRole !== undefined && isActorRole(actorRole) ? actorRole : "all",
    action: action?.trim().slice(0, 120) ?? "",
    targetType:
      targetType !== undefined && isTargetType(targetType) ? targetType : "all",
    from: from !== undefined && isDateInput(from) ? from : "",
    to: to !== undefined && isDateInput(to) ? to : "",
  };
}

export function hasAuditFilters(filters: AuditFiltersState): boolean {
  return (
    filters.actorRole !== "all" ||
    filters.action.length > 0 ||
    filters.targetType !== "all" ||
    filters.from.length > 0 ||
    filters.to.length > 0
  );
}

/**
 * Converts the date inputs to the inclusive UTC instants the contract expects.
 * A date input is a calendar day, so `from` starts at 00:00 and `to` ends at
 * 23:59:59.999.
 */
export function auditQueryFromFilters(
  filters: AuditFiltersState,
): AuditExportQuery {
  const query: AuditExportQuery = {};
  if (filters.actorRole !== "all") query.actorRole = filters.actorRole;
  if (filters.action.length > 0) query.action = filters.action;
  if (filters.targetType !== "all") query.targetType = filters.targetType;
  if (isDateInput(filters.from)) query.from = `${filters.from}T00:00:00.000Z`;
  if (isDateInput(filters.to)) query.to = `${filters.to}T23:59:59.999Z`;
  return query;
}

/**
 * Re-validates a query submitted to the export action. The client only sends
 * values it parsed from the URL, but a server action must not trust that.
 */
export function sanitiseAuditExportQuery(
  input: AuditExportQuery,
): AuditExportQuery | null {
  const query: AuditExportQuery = {};
  if (input.actorRole !== undefined) {
    if (!isActorRole(input.actorRole)) return null;
    query.actorRole = input.actorRole;
  }
  if (input.action !== undefined) {
    const action = input.action.trim();
    if (action.length === 0 || action.length > 120) return null;
    query.action = action;
  }
  if (input.targetType !== undefined) {
    if (!isTargetType(input.targetType)) return null;
    query.targetType = input.targetType;
  }
  if (input.from !== undefined) {
    if (!isDateTime(input.from)) return null;
    query.from = input.from;
  }
  if (input.to !== undefined) {
    if (!isDateTime(input.to)) return null;
    query.to = input.to;
  }
  if (
    query.from !== undefined &&
    query.to !== undefined &&
    Date.parse(query.from) > Date.parse(query.to)
  ) {
    return null;
  }
  return query;
}

export function auditHref(
  filters: AuditFiltersState,
  cursor?: string | null,
): string {
  const search = new URLSearchParams();
  if (filters.actorRole !== "all") search.set("actorRole", filters.actorRole);
  if (filters.action.length > 0) search.set("action", filters.action);
  if (filters.targetType !== "all") search.set("targetType", filters.targetType);
  if (filters.from.length > 0) search.set("from", filters.from);
  if (filters.to.length > 0) search.set("to", filters.to);
  if (cursor !== undefined && cursor !== null && cursor.length > 0) {
    search.set("cursor", cursor);
  }
  const query = search.toString();
  return query.length === 0 ? "/admin/audit" : `/admin/audit?${query}`;
}

/**
 * Typed C-002 admin client (`.contracts/api/C-002-admin-api.yaml`).
 *
 * This module is the only path from the console to the admin API. Every call
 * carries the staff bearer token and a correlation identifier, and every shape
 * comes from the frozen contract's entity projections. It runs on the server
 * only: the bearer token is read from the `HttpOnly` cookie by the caller and
 * never reaches a client bundle.
 */

export type ReportSource = "user" | "safety_check";
export type ReportStatus = "open" | "triaged" | "resolved" | "dismissed";
export type ReportCategory =
  | "harassment"
  | "impersonation"
  | "sexual"
  | "self_harm"
  | "spam"
  | "privacy"
  | "safety";
export type HoldCategory =
  | "self_harm"
  | "violence"
  | "sexual"
  | "coercion"
  | "unclassified";
export type HoldStatus = "held" | "cleared" | "blocked";
export type SenderType = "human" | "shadow" | "system";
export type MessageStatus = "sent" | "delivered" | "failed" | "held" | "blocked";
export type UserStatus = "active" | "suspended" | "pending" | "deleted";
export type ShadowStatus = "active" | "paused" | "revoked";
export type ThreadKind = "shadow_shadow" | "owner_shadow";
export type ThreadStatus = "active" | "paused" | "closed";

export interface Report {
  id: string;
  reporterUserId: string | null;
  reporterRef: string | null;
  source: ReportSource;
  holdId: string | null;
  threadId: string;
  messageId: string;
  category: ReportCategory;
  detail: string;
  status: ReportStatus;
  createdAt: string;
  resolvedAt: string | null;
}

export interface MessageHold {
  id: string;
  messageId: string;
  category: HoldCategory;
  severity: number | null;
  reason: string;
  status: HoldStatus;
  reviewedByUserId: string | null;
  reviewedAt: string | null;
  createdAt: string;
}

export interface Thread {
  id: string;
  kind: ThreadKind;
  status: ThreadStatus;
  disclosureState: "labeled" | "acknowledged";
  createdAt: string;
  lastMessageAt: string;
}

export interface ThreadParticipant {
  id: string;
  threadId: string;
  userId: string;
  role: "owner" | "recipient" | "observer";
  joinedAt: string;
}

export interface Message {
  id: string;
  threadId: string;
  senderType: SenderType;
  senderUserId: string | null;
  senderShadowId: string | null;
  body: string;
  disclosureLabel: string;
  status: MessageStatus;
  createdAt: string;
}

export interface Action {
  id: string;
  threadId: string;
  actorShadowId: string;
  ownerUserId: string;
  category: string;
  targetService: string;
  description: string;
  riskLevel: string;
  status: string;
  reversible: boolean;
  costCents: number;
  externalReference: string | null;
  createdAt: string;
  executedAt: string | null;
}

export interface Friendship {
  id: string;
  requesterId: string;
  addresseeId: string;
  status: string;
  shadowConsent: string;
  createdAt: string;
  respondedAt: string | null;
}

export interface AdminUserView {
  id: string;
  displayName: string;
  status: UserStatus;
}

export interface ShadowView {
  id: string;
  userId: string;
  name: string;
  tone: "plain" | "warm" | "formal";
  status: ShadowStatus;
  modelVersion: string;
  createdAt: string;
}

/** One case assembled from the entities Screen 21 reads (C-002 revision 1). */
export interface AdminCaseDetail {
  report: Report;
  hold?: MessageHold | null;
  thread?: Thread | null;
  participants: ThreadParticipant[];
  messages: Message[];
  actions: Action[];
  friendship?: Friendship | null;
  reporter?: AdminUserView | null;
  reporterAccountDeleted: boolean;
  owner?: AdminUserView | null;
  shadow?: ShadowView | null;
}

/** The C-002 Session envelope; only the fields the console projects are typed. */
export interface AdminSession {
  accessToken: string;
  refreshToken: string;
  tokenType: "Bearer";
  expiresIn: number;
  user: {
    id: string;
    displayName: string;
    role: string;
  };
}

export interface AdminChallenge {
  challengeId: string;
  expiresAt: string;
}

export type ApiFailureCode =
  | "network"
  | "bad_request"
  | "unauthenticated"
  | "forbidden"
  | "not_found"
  | "conflict"
  | "validation"
  | "rate_limited"
  | "server_error"
  | "unavailable"
  | "unexpected";

export interface ApiFailure {
  code: ApiFailureCode;
  status: number;
  correlationId?: string;
  retryAfterSeconds?: number;
}

export type ApiResult<T> = { ok: true; data: T } | { ok: false; failure: ApiFailure };

const STATUS_CODES: Readonly<Record<number, ApiFailureCode>> = {
  400: "bad_request",
  401: "unauthenticated",
  403: "forbidden",
  404: "not_found",
  409: "conflict",
  422: "validation",
  429: "rate_limited",
  500: "server_error",
  503: "unavailable",
};

function failureCodeForStatus(status: number): ApiFailureCode {
  return STATUS_CODES[status] ?? "unexpected";
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function retryAfter(response: Response): number | undefined {
  const header = response.headers.get("Retry-After");
  if (header === null) return undefined;
  const seconds = Number.parseInt(header, 10);
  return Number.isFinite(seconds) && seconds >= 0 ? seconds : undefined;
}

async function failureFromResponse(response: Response): Promise<ApiFailure> {
  let correlationId: string | undefined;
  const contentType = response.headers.get("Content-Type") ?? "";
  if (
    contentType.includes("application/problem+json") ||
    contentType.includes("application/json")
  ) {
    try {
      const problem: unknown = await response.json();
      if (
        isRecord(problem) &&
        typeof problem.correlationId === "string" &&
        problem.correlationId.length > 0
      ) {
        correlationId = problem.correlationId;
      }
    } catch {
      correlationId = undefined;
    }
  }
  const seconds = retryAfter(response);
  return {
    code: failureCodeForStatus(response.status),
    status: response.status,
    ...(correlationId === undefined ? {} : { correlationId }),
    ...(seconds === undefined ? {} : { retryAfterSeconds: seconds }),
  };
}

/**
 * Resolves the gateway address once at the server boundary. Development
 * defaults to the local API; a deployed environment must name its gateway.
 */
export function resolveAdminApiBaseUrl(): string {
  const configured = process.env.UMBRA_API_BASE_URL?.trim();
  if (configured !== undefined && configured.length > 0) {
    return configured.replace(/\/+$/u, "");
  }
  if (process.env.NODE_ENV !== "production") return "http://localhost:8000";
  throw new Error("UMBRA_API_BASE_URL is not configured for this deployment.");
}

interface RequestOptions {
  method: "GET" | "POST";
  path: string;
  accessToken?: string;
  body?: unknown;
  fetch?: typeof globalThis.fetch;
}

async function request<T>(options: RequestOptions): Promise<ApiResult<T>> {
  const fetcher = options.fetch ?? globalThis.fetch;
  const url = new URL(options.path, `${resolveAdminApiBaseUrl()}/`);
  const headers = new Headers({
    Accept: "application/json",
    "X-Correlation-Id": crypto.randomUUID(),
  });
  if (options.accessToken !== undefined) {
    headers.set("Authorization", `Bearer ${options.accessToken}`);
  }
  const body =
    options.body === undefined ? undefined : JSON.stringify(options.body);
  if (body !== undefined) headers.set("Content-Type", "application/json");

  try {
    const response = await fetcher(url, {
      method: options.method,
      headers,
      ...(body === undefined ? {} : { body }),
      cache: "no-store",
    });
    if (!response.ok) {
      return { ok: false, failure: await failureFromResponse(response) };
    }
    if (response.status === 204) return { ok: true, data: undefined as T };
    const contentType = response.headers.get("Content-Type") ?? "";
    if (!contentType.includes("application/json")) {
      return { ok: true, data: undefined as T };
    }
    return { ok: true, data: (await response.json()) as T };
  } catch {
    return { ok: false, failure: { code: "network", status: 0 } };
  }
}

export function createAdminChallenge(
  email: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminChallenge>> {
  return request<AdminChallenge>({
    method: "POST",
    path: "/v1/admin/auth/challenges",
    body: { email },
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function createAdminSession(
  challengeId: string,
  code: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminSession>> {
  return request<AdminSession>({
    method: "POST",
    path: "/v1/admin/auth/sessions",
    body: { challengeId, code },
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function refreshAdminSession(
  refreshToken: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminSession>> {
  return request<AdminSession>({
    method: "POST",
    path: "/v1/admin/auth/refresh",
    body: { refreshToken },
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function signOutAdmin(
  accessToken: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<void>> {
  return request<void>({
    method: "POST",
    path: "/v1/admin/auth/sign-out",
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export interface ReportPage {
  items: Report[];
  nextCursor: string | null;
}

export interface AdminMetrics {
  openReports: number;
  safetyHolds: number;
  failedActions: number;
  generatedAt: string;
}

/** Screen 22 reads append-only audit entries (C-002 `listAuditEvents`). */
export type AuditActorRole =
  | "user"
  | "support"
  | "trust_safety"
  | "trust_safety_lead"
  | "system";
export type AuditTargetType =
  | "user"
  | "shadow"
  | "thread"
  | "message"
  | "action"
  | "report";

export interface AuditEvent {
  id: string;
  actorId: string;
  actorRole: AuditActorRole;
  action: string;
  targetType: AuditTargetType;
  targetId: string;
  reason: string;
  createdAt: string;
}

export interface AuditEventPage {
  items: AuditEvent[];
  nextCursor: string | null;
}

/** The export envelope; `truncated` is true above the 10,000-row cap. */
export interface AuditExport {
  items: AuditEvent[];
  truncated: boolean;
  generatedAt: string;
}

export interface AuditEventQuery {
  actorRole?: AuditActorRole;
  action?: string;
  targetType?: AuditTargetType;
  from?: string;
  to?: string;
  cursor?: string;
  limit?: number;
}

export type AuditExportQuery = Omit<AuditEventQuery, "cursor" | "limit">;

export interface ReportQueueQuery {
  status?: ReportStatus;
  category?: ReportCategory;
  cursor?: string;
  limit?: number;
}

export function listAdminReports(
  accessToken: string,
  query: ReportQueueQuery = {},
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<ReportPage>> {
  const search = new URLSearchParams();
  search.set("limit", String(query.limit ?? 25));
  if (query.status !== undefined) search.set("status", query.status);
  if (query.category !== undefined) search.set("category", query.category);
  if (query.cursor !== undefined) search.set("cursor", query.cursor);
  return request<ReportPage>({
    method: "GET",
    path: `/v1/admin/reports?${search.toString()}`,
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function getAdminMetrics(
  accessToken: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminMetrics>> {
  return request<AdminMetrics>({
    method: "GET",
    path: "/v1/admin/metrics",
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function getAdminCase(
  accessToken: string,
  reportId: string,
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminCaseDetail>> {
  return request<AdminCaseDetail>({
    method: "GET",
    path: `/v1/admin/reports/${encodeURIComponent(reportId)}`,
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function resolveAdminReport(
  accessToken: string,
  reportId: string,
  input: { status: "resolved" | "dismissed"; reason: string },
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<Report>> {
  return request<Report>({
    method: "POST",
    path: `/v1/admin/reports/${encodeURIComponent(reportId)}/resolution`,
    accessToken,
    body: input,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

export function decideMessageHold(
  accessToken: string,
  holdId: string,
  input: { status: "cleared" | "blocked"; reason: string },
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<MessageHold>> {
  return request<MessageHold>({
    method: "POST",
    path: `/v1/admin/holds/${encodeURIComponent(holdId)}/decision`,
    accessToken,
    body: input,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

function auditSearch(query: AuditExportQuery): URLSearchParams {
  const search = new URLSearchParams();
  if (query.actorRole !== undefined) search.set("actorRole", query.actorRole);
  if (query.action !== undefined && query.action.length > 0) {
    search.set("action", query.action);
  }
  if (query.targetType !== undefined) search.set("targetType", query.targetType);
  if (query.from !== undefined) search.set("from", query.from);
  if (query.to !== undefined) search.set("to", query.to);
  return search;
}

/** Reads one page of the append-only audit log, newest first (Screen 22). */
export function listAuditEvents(
  accessToken: string,
  query: AuditEventQuery = {},
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AuditEventPage>> {
  const search = auditSearch(query);
  search.set("limit", String(query.limit ?? 50));
  if (query.cursor !== undefined) search.set("cursor", query.cursor);
  return request<AuditEventPage>({
    method: "GET",
    path: `/v1/admin/audit-events?${search.toString()}`,
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

/**
 * Exports the filtered audit range. The gateway caps the response at 10,000
 * rows and sets `truncated`; the console never derives that state from a page.
 */
export function exportAuditEvents(
  accessToken: string,
  query: AuditExportQuery = {},
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AuditExport>> {
  const search = auditSearch(query);
  return request<AuditExport>({
    method: "GET",
    path: `/v1/admin/audit-events/export${
      search.size === 0 ? "" : `?${search.toString()}`
    }`,
    accessToken,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

/** Stops a shadow from sending or acting (Screen 21; FEAT-014). */
export function suspendShadow(
  accessToken: string,
  shadowId: string,
  input: { reason: string },
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<ShadowView>> {
  return request<ShadowView>({
    method: "POST",
    path: `/v1/admin/shadows/${encodeURIComponent(shadowId)}/suspension`,
    accessToken,
    body: input,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

/** Suspends an owner account (Screen 21; FEAT-014). */
export function suspendUser(
  accessToken: string,
  userId: string,
  input: { reason: string },
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AdminUserView>> {
  return request<AdminUserView>({
    method: "POST",
    path: `/v1/admin/users/${encodeURIComponent(userId)}/suspension`,
    accessToken,
    body: input,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

/** Records an audited warning; the returned AuditEvent is its only record. */
export function warnUser(
  accessToken: string,
  userId: string,
  input: { reason: string },
  fetch?: typeof globalThis.fetch,
): Promise<ApiResult<AuditEvent>> {
  return request<AuditEvent>({
    method: "POST",
    path: `/v1/admin/users/${encodeURIComponent(userId)}/warnings`,
    accessToken,
    body: input,
    ...(fetch === undefined ? {} : { fetch }),
  });
}

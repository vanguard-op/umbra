/**
 * Typed failure mapping for C-001 (RFC 9457 problem details).
 *
 * A screen never renders `Problem.detail`: it is provider text and may carry rule or stack wording
 * the contract does not expose to an owner. Screens map `code` to their declared error copy and use
 * `correlationId` only where the specification asks the owner to quote it.
 */

/** Internal shape of the contract's Problem body. Kept off the screen-facing failure surface. */
export interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance?: string;
  correlationId: string;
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
  /** HTTP status, or 0 when the request never reached the gateway. */
  status: number;
  correlationId?: string;
  retryAfterSeconds?: number;
  problem?: ProblemDetails;
}

export type ApiResult<T> =
  | { ok: true; data: T }
  | { ok: false; failure: ApiFailure };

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

export function failureCodeForStatus(status: number): ApiFailureCode {
  return STATUS_CODES[status] ?? "unexpected";
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function parseProblem(value: unknown): ProblemDetails | undefined {
  if (!isRecord(value)) return undefined;
  if (typeof value.type !== "string" || typeof value.status !== "number") return undefined;
  if (typeof value.title !== "string" || typeof value.detail !== "string") return undefined;
  if (typeof value.correlationId !== "string") return undefined;
  return {
    type: value.type,
    title: value.title,
    status: value.status,
    detail: value.detail,
    ...(typeof value.instance === "string" ? { instance: value.instance } : {}),
    correlationId: value.correlationId,
  };
}

function retryAfter(response: Response): number | undefined {
  const header = response.headers.get("Retry-After");
  if (header === null) return undefined;
  const seconds = Number.parseInt(header, 10);
  return Number.isFinite(seconds) && seconds >= 0 ? seconds : undefined;
}

/**
 * Builds the typed failure for a non-2xx response. A body that is not a complete Problem still
 * yields a failure from the status code, so a proxy error page never reaches a screen as a shape.
 */
export async function failureFromResponse(response: Response): Promise<ApiFailure> {
  let problem: ProblemDetails | undefined;
  const contentType = response.headers.get("Content-Type") ?? "";
  if (contentType.includes("application/problem+json") || contentType.includes("application/json")) {
    try {
      problem = parseProblem(await response.json());
    } catch {
      problem = undefined;
    }
  }

  const retryAfterSeconds = retryAfter(response);
  return {
    code: failureCodeForStatus(response.status),
    status: response.status,
    ...(problem === undefined ? {} : { correlationId: problem.correlationId, problem }),
    ...(retryAfterSeconds === undefined ? {} : { retryAfterSeconds }),
  };
}

/** A request that never reached the gateway: offline, DNS, TLS, or an aborted fetch. */
export function networkFailure(): ApiFailure {
  return { code: "network", status: 0 };
}

/** True when an expired access token is the likely cause and a refresh may recover the call. */
export function isUnauthenticated(failure: ApiFailure): boolean {
  return failure.code === "unauthenticated";
}

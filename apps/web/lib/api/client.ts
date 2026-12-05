/**
 * Typed C-001 client.
 *
 * The request and response shapes come from `schema.d.ts`, generated from
 * `.contracts/api/C-001-owner-recipient-api.yaml`; the operation table comes from the contract's
 * `operationId`, method, and path. Nothing in a screen or server action hand-writes a payload shape
 * or an endpoint URL.
 *
 * This module runs on the server only. It takes the bearer token as an argument and never reads the
 * session cookie itself, so a token cannot be pulled into a client bundle by importing the client.
 */
import { failureFromResponse, networkFailure, type ApiResult } from "./failures";
import { OPERATIONS, type OperationId } from "./operations";
import type { operations } from "./schema";

type OperationSpec<K extends OperationId> = operations[K];

type SuccessStatus = 200 | 201 | 202 | 204;

type JsonContent<R> = R extends { content: { "application/json": infer D } } ? D : undefined;

/**
 * The success body for an operation. A response with no JSON content resolves to `undefined`
 * rather than a fabricated empty object, so a caller cannot mistake a 202 for a resource.
 */
export type ResultData<K extends OperationId> = JsonContent<
  OperationSpec<K>["responses"][Extract<keyof OperationSpec<K>["responses"], SuccessStatus>]
>;

type PathParams<K extends OperationId> = NonNullable<OperationSpec<K>["parameters"]["path"]>;
type QueryParams<K extends OperationId> = NonNullable<OperationSpec<K>["parameters"]["query"]>;

type JsonBody<RequestBody> = RequestBody extends {
  content: { "application/json": infer Body };
}
  ? Body
  : never;

type MultipartBody<RequestBody> = RequestBody extends {
  content: { "multipart/form-data": unknown };
}
  ? FormData
  : never;

/**
 * The body shape a request carries. A request body C-001 marks optional (createInvite) still has a
 * JSON type; matching only a required `requestBody` would collapse it to `never` and reject the body.
 */
type BodyContent<RequestBody> = [JsonBody<RequestBody>] extends [never]
  ? MultipartBody<RequestBody>
  : JsonBody<RequestBody>;

type PathOptions<K extends OperationId> = [PathParams<K>] extends [never]
  ? object
  : { path: PathParams<K> };

type QueryOptions<K extends OperationId> = [QueryParams<K>] extends [never]
  ? object
  : { query?: QueryParams<K> };

type BodyOptions<K extends OperationId> = OperationSpec<K> extends { requestBody: infer RequestBody }
  ? [BodyContent<RequestBody>] extends [never]
    ? object
    : { body: BodyContent<RequestBody> }
  : OperationSpec<K> extends { requestBody?: infer RequestBody }
    ? [BodyContent<RequestBody>] extends [never]
      ? object
      : { body?: BodyContent<RequestBody> }
    : object;

export type CallOptions<K extends OperationId> = {
  signal?: AbortSignal;
  /** Extra headers for a transport concern the contract leaves to the caller, never a body field. */
  headers?: Record<string, string>;
  /** Required by C-001 for a message, execution, undo, approval decision, or invite resolution. */
  idempotencyKey?: string;
  responseType?: "json" | "blob" | "text";
} & PathOptions<K> &
  QueryOptions<K> &
  BodyOptions<K>;

export interface C001ClientOptions {
  baseUrl: string;
  /** Omitted for a public operation: age attestation, registration, sign-in, refresh, or invite read. */
  accessToken?: string;
  /** Injected so tests and route handlers can supply their own fetch without a live gateway. */
  fetch?: typeof globalThis.fetch;
  defaultHeaders?: Record<string, string>;
}

export interface ApiCaller {
  <K extends OperationId>(
    id: K,
    options?: CallOptions<K> & { responseType?: "json" },
  ): Promise<ApiResult<ResultData<K>>>;
  <K extends OperationId>(
    id: K,
    options: CallOptions<K> & { responseType: "blob" },
  ): Promise<ApiResult<Blob>>;
  <K extends OperationId>(
    id: K,
    options: CallOptions<K> & { responseType: "text" },
  ): Promise<ApiResult<string>>;
}

export interface C001Client {
  baseUrl: string;
  call: ApiCaller;
}

interface RuntimeOptions {
  signal?: AbortSignal;
  headers?: Record<string, string>;
  idempotencyKey?: string;
  responseType?: "json" | "blob" | "text";
  path?: Record<string, unknown>;
  query?: Record<string, unknown>;
  body?: unknown;
}

const ABORTED: ApiResult<never> = {
  ok: false,
  failure: { code: "network", status: 0 },
};

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

function fillPath(template: string, params: Record<string, unknown> | undefined): string {
  if (params === undefined) return template;
  return template.replace(/\{([^}]+)\}/gu, (whole, name: string) => {
    const value = params[name];
    return value === undefined || value === null ? whole : encodeURIComponent(String(value));
  });
}

function appendQuery(url: URL, query: Record<string, unknown> | undefined): void {
  if (query === undefined) return;
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null) continue;
    if (Array.isArray(value)) {
      for (const item of value) {
        if (item !== undefined && item !== null) url.searchParams.append(key, String(item));
      }
      continue;
    }
    url.searchParams.set(key, String(value));
  }
}

function isFormData(value: unknown): value is FormData {
  return typeof FormData !== "undefined" && value instanceof FormData;
}

async function readSuccessBody(response: Response, responseType: string): Promise<unknown> {
  if (responseType === "blob") return response.blob();
  if (responseType === "text") return response.text();
  if (response.status === 204 || response.headers.get("Content-Length") === "0") return undefined;
  const contentType = response.headers.get("Content-Type") ?? "";
  if (!contentType.includes("application/json")) return undefined;
  return response.json();
}

/**
 * Resolves the gateway address once at the server boundary. Development defaults to the local API;
 * a deployed environment must name its gateway. The variable carries no secret.
 */
export function resolveApiBaseUrl(): string {
  const configured = process.env.UMBRA_API_BASE_URL?.trim();
  if (configured !== undefined && configured.length > 0) {
    return configured.replace(/\/+$/u, "");
  }
  if (process.env.NODE_ENV !== "production") return "http://localhost:8000";
  throw new Error("UMBRA_API_BASE_URL is not configured for this deployment.");
}

/**
 * Creates a client bound to one base URL and one bearer token. One instance serves one request's
 * work: tokens are short-lived and never cached beyond the call that read them from the session.
 */
export function createC001Client(options: C001ClientOptions): C001Client {
  const fetcher = options.fetch ?? globalThis.fetch;
  const baseUrl = options.baseUrl.replace(/\/+$/u, "");

  const call = async (id: OperationId, raw?: RuntimeOptions): Promise<ApiResult<unknown>> => {
    const operation = OPERATIONS[id];
    const request: RuntimeOptions = raw ?? {};
    const url = new URL(fillPath(operation.path, request.path), `${baseUrl}/`);
    appendQuery(url, request.query);

    const headers = new Headers(options.defaultHeaders);
    for (const [key, value] of Object.entries(request.headers ?? {})) {
      headers.set(key, value);
    }
    headers.set("Accept", request.responseType === "blob" ? "*/*" : "application/json");
    if (options.accessToken !== undefined) {
      headers.set("Authorization", `Bearer ${options.accessToken}`);
    }
    if (request.idempotencyKey !== undefined) {
      headers.set("Idempotency-Key", request.idempotencyKey);
    }

    let body: BodyInit | undefined;
    if (request.body !== undefined) {
      if (isFormData(request.body)) {
        body = request.body;
      } else {
        headers.set("Content-Type", "application/json");
        body = JSON.stringify(request.body);
      }
    }

    try {
      const response = await fetcher(url, {
        method: operation.method,
        headers,
        ...(body === undefined ? {} : { body }),
        ...(request.signal === undefined ? {} : { signal: request.signal }),
        cache: "no-store",
      });

      if (!response.ok) {
        return { ok: false, failure: await failureFromResponse(response) };
      }

      const data = await readSuccessBody(response, request.responseType ?? "json");
      return { ok: true, data };
    } catch (error) {
      if (isAbortError(error)) return ABORTED;
      return { ok: false, failure: networkFailure() };
    }
  };

  return { baseUrl, call: call as ApiCaller };
}

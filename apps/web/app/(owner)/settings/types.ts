import type { ApiFailureCode } from "../../../lib/api/failures";

/**
 * Result shape a settings server action returns to its caller.
 *
 * The action never forwards `Problem.detail`: it is provider text. The screen maps the typed code
 * to its own copy, exactly as it does for a server-rendered read failure (C-001, RFC 9457).
 */
export type ActionErrorCode = ApiFailureCode | "invalid";

export type ActionResult =
  | { ok: true }
  | { ok: false; code: ActionErrorCode; correlationId?: string };

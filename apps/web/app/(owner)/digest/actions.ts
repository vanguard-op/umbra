"use server";

/**
 * The one write Screen 27 owns: rebuilding a digest that failed (C-001 `retryDigest`,
 * FEAT-012, Screen 27 → Retry digest).
 *
 * The gateway refuses the retry with 409 unless the caller's latest digest is failed, so the
 * screen maps that code to its own copy instead of surfacing the provider message.
 */
import { revalidatePath } from "next/cache";

import type { ApiFailureCode } from "../../../lib/api/failures";
import { getSessionApi } from "../../../lib/api/server";

export type DigestRetryResult =
  | { readonly ok: true }
  | { readonly ok: false; readonly code: ApiFailureCode };

export async function retryDigestAction(): Promise<DigestRetryResult> {
  const api = await getSessionApi();
  if (api === null) return { ok: false, code: "unauthenticated" };

  const result = await api.client.call("retryDigest");
  if (!result.ok) return { ok: false, code: result.failure.code };

  revalidatePath("/digest");
  revalidatePath("/home");
  return { ok: true };
}

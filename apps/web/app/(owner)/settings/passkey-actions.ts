"use server";

import { revalidatePath } from "next/cache";

import { actionFailure, ownerClient } from "./session";
import type { ActionResult } from "./types";

/**
 * Removes one registered passkey (C-001 `removePasskey`, Screen 18, NFR-019).
 *
 * The action validates only the identifier shape. Whether the account may remove this particular
 * passkey (for example, the last remaining sign-in method) is the gateway's rule; a typed failure
 * comes back to the screen unchanged, so the view never assumes it can force the delete through.
 */
export async function removePasskeyAction(passkeyId: string): Promise<ActionResult> {
  if (typeof passkeyId !== "string" || passkeyId.length === 0) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("removePasskey", {
    path: { passkeyId },
  });
  if (!result.ok) return actionFailure(result.failure);

  revalidatePath("/settings");
  return { ok: true };
}

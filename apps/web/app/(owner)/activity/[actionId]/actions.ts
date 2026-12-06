"use server";

/**
 * Undo for Screen 16 (FEAT-008, C-001 `undoAction`).
 *
 * The write validates the session and the client-generated idempotency key here, whatever the
 * client checked, and revalidates the action log, the detail screen, and Home after the server
 * confirms it. Provider text never crosses this boundary: a failure keeps its typed code.
 */
import { revalidatePath } from "next/cache";

import type { components } from "../../../../lib/api/schema";
import { actionFailure, ownerClient } from "../../settings/session";
import type { ActionErrorCode } from "../../settings/types";

export type ActionRecord = components["schemas"]["Action"];

export type UndoActionResult =
  | { ok: true; action: ActionRecord }
  | { ok: false; code: ActionErrorCode; correlationId?: string };

export interface UndoActionInput {
  actionId: string;
  idempotencyKey: string;
}

/**
 * Reverses one executed, reversible action. A replay with the same key is safe; the gateway returns
 * the first result. A conflict means the action already changed, which the screen explains rather
 * than retrying blindly.
 */
export async function undoAction(input: UndoActionInput): Promise<UndoActionResult> {
  const actionId = typeof input.actionId === "string" ? input.actionId.trim() : "";
  const idempotencyKey =
    typeof input.idempotencyKey === "string" ? input.idempotencyKey.trim() : "";
  if (actionId.length === 0 || idempotencyKey.length < 8) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("undoAction", {
    path: { actionId },
    idempotencyKey,
  });
  if (!result.ok) return actionFailure(result.failure);

  revalidatePath("/activity");
  revalidatePath(`/activity/${actionId}`);
  revalidatePath("/home");
  return { ok: true, action: result.data };
}

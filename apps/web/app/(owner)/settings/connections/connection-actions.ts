"use server";

/**
 * Server actions for Screen 14 (FEAT-006, C-001).
 *
 * Connecting starts the provider consent flow: the action asks C-001 for the authorization URL and
 * returns it to the client, which opens it in a browser window. Disconnecting revokes the grant.
 * Both validate the session and the input on the server, and neither forwards provider text.
 */
import { revalidatePath } from "next/cache";

import type { components } from "../../../../lib/api/schema";
import { actionFailure, ownerClient } from "../session";
import type { ActionErrorCode, ActionResult } from "../types";

export type Provider = components["schemas"]["provider"];

export type ConnectionStartResult =
  | { ok: true; authorizationUrl: string }
  | { ok: false; code: ActionErrorCode; correlationId?: string };

export interface StartConnectionInput {
  provider: string;
}

export interface RevokeConnectionInput {
  connectionId: string;
}

function isProvider(value: string): value is Provider {
  return value === "google" || value === "microsoft" || value === "stripe";
}

/**
 * Creates a provider authorization request. The URL is transport-only: it is returned to the caller
 * and opened immediately, and it is never stored in the application database.
 */
export async function startConnectionAction(
  input: StartConnectionInput,
): Promise<ConnectionStartResult> {
  if (!isProvider(input.provider)) return { ok: false, code: "invalid" };

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["CreateConnectionAuthorizationRequest"] = {
    provider: input.provider,
  };
  const result = await owner.client.call("createConnectionAuthorization", { body });
  if (!result.ok) return actionFailure(result.failure);

  return { ok: true, authorizationUrl: result.data.authorizationUrl };
}

/** Revokes one grant. A success means the shadow can no longer act in that account. */
export async function revokeConnectionAction(
  input: RevokeConnectionInput,
): Promise<ActionResult> {
  const connectionId =
    typeof input.connectionId === "string" ? input.connectionId.trim() : "";
  if (connectionId.length === 0) return { ok: false, code: "invalid" };

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("revokeConnection", {
    path: { connectionId },
  });
  if (!result.ok) return actionFailure(result.failure);

  revalidatePath("/settings/connections");
  return { ok: true };
}

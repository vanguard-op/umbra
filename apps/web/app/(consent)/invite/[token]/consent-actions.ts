"use server";

/**
 * Consent writes for the public invite route (Flow 2, step 7; C-001 invitation resolution).
 *
 * The route reads the invitation publicly, but resolving it needs an authenticated recipient. The
 * client keeps one idempotency key per chosen scope, so a retry after a gateway failure replays the
 * first resolution instead of consuming the link twice.
 */
import { redirect } from "next/navigation";

import type { ApiFailure } from "../../../../lib/api/failures";
import { sanitizeReturnPath } from "../../../../lib/auth/return-path";
import { clearSession } from "../../../../lib/auth/session";

import {
  actionFailureCode,
  sessionClient,
} from "../../../(owner)/friends/action-support";
import type { ResolveInviteResult } from "../../../(owner)/friends/action-types";

type ShadowConsentValue = "none" | "one_time" | "persistent";

function isShadowConsent(value: unknown): value is ShadowConsentValue {
  return value === "none" || value === "one_time" || value === "persistent";
}

/** A used or unknown invite is a dead link to the visitor, not a server error. */
function inviteFailureCode(failure: ApiFailure) {
  if (failure.code === "not_found") return "expired" as const;
  return actionFailureCode(failure);
}

export interface ResolveInviteActionInput {
  token: string;
  shadowConsent: string;
  idempotencyKey: string;
}

/**
 * Resolves the invitation with the recipient's scope, then completes the acceptance.
 *
 * `resolveInvite` records the scope and the pending friendship; the recipient is that friendship's
 * addressee, so the same recipient accepting it is what emits EVT-007 and makes the connection
 * visible in Friends (Flow 2, step 8). A conflict means a previous attempt already accepted it.
 */
export async function resolveInviteAction(
  input: ResolveInviteActionInput,
): Promise<ResolveInviteResult> {
  const token = typeof input.token === "string" ? input.token.trim() : "";
  const idempotencyKey =
    typeof input.idempotencyKey === "string" ? input.idempotencyKey.trim() : "";

  if (token.length === 0 || idempotencyKey.length === 0 || !isShadowConsent(input.shadowConsent)) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const resolved = await auth.client.call("resolveInvite", {
    path: { inviteToken: token },
    body: { shadowConsent: input.shadowConsent },
    idempotencyKey,
  });
  if (!resolved.ok) return { ok: false, code: inviteFailureCode(resolved.failure) };

  const me = await auth.client.call("getCurrentUser");
  if (!me.ok) return { ok: false, code: actionFailureCode(me.failure) };

  if (resolved.data.addresseeId === me.data.id) {
    const accepted = await auth.client.call("decideFriendship", {
      path: { friendshipId: resolved.data.id },
      body: { status: "accepted", shadowConsent: input.shadowConsent },
    });
    if (!accepted.ok && accepted.failure.code !== "conflict") {
      return { ok: false, code: actionFailureCode(accepted.failure) };
    }
  }

  redirect("/friends/requests?invite=resolved");
}

export interface DeclineInviteActionInput {
  token: string;
  idempotencyKey: string;
}

/**
 * Declines an invitation without giving a reason (Flow 2, alternate path A).
 *
 * The contract has no separate decline-invite operation, so the invitation is resolved with no
 * shadow contact and the resulting pending friendship is declined at once: the link is consumed and
 * the request closes. Retrying with the same key replays the resolution and repeats only the decline.
 */
export async function declineInviteAction(
  input: DeclineInviteActionInput,
): Promise<ResolveInviteResult> {
  const token = typeof input.token === "string" ? input.token.trim() : "";
  const idempotencyKey =
    typeof input.idempotencyKey === "string" ? input.idempotencyKey.trim() : "";

  if (token.length === 0 || idempotencyKey.length === 0) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const resolved = await auth.client.call("resolveInvite", {
    path: { inviteToken: token },
    body: { shadowConsent: "none" },
    idempotencyKey,
  });
  if (!resolved.ok) return { ok: false, code: inviteFailureCode(resolved.failure) };

  const me = await auth.client.call("getCurrentUser");
  if (!me.ok) return { ok: false, code: actionFailureCode(me.failure) };

  if (resolved.data.addresseeId === me.data.id) {
    const declined = await auth.client.call("decideFriendship", {
      path: { friendshipId: resolved.data.id },
      body: { status: "declined" },
    });
    if (!declined.ok && declined.failure.code !== "conflict") {
      return { ok: false, code: actionFailureCode(declined.failure) };
    }
  }

  redirect("/friends/requests?invite=declined");
}

/**
 * Switches to another account from the consent route (Flow 2, alternate path D).
 *
 * The current session is cleared first, then the visitor starts the signed-out flow with this
 * invitation as the return path. Only a same-origin path survives sanitisation.
 */
export async function switchAccountAction(returnTo: string): Promise<void> {
  await clearSession();
  const safe = sanitizeReturnPath(returnTo);
  redirect(`/welcome?next=${encodeURIComponent(safe ?? "/friends")}`);
}

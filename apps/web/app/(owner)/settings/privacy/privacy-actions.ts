"use server";

import { redirect } from "next/navigation";

import { clearSession } from "../../../../lib/auth/session";
import { returnPathFor } from "../../../../lib/auth/return-path";

import { actionFailure, ownerClient } from "../session";
import type { ActionResult } from "../types";

/**
 * The deletion request's outcome (C-001 `deleteCurrentUser`, Screen 24, FEAT-015).
 *
 * `alreadyPending` is the 409 a surviving session gets after another device accepted the request:
 * nothing new is accepted, the account is already out of use, and the screen shows the same pending
 * notice without revealing anything else about the account (FEAT-015 → Edge Cases).
 */
export type DeletionResult =
  | { ok: true; alreadyPending: boolean }
  | Extract<ActionResult, { ok: false }>;

/** Where sign-in returns after an expired session is renewed (Global Flow: Authentication gate). */
const RETURN_PATH = returnPathFor("/settings/privacy", "");

/**
 * Requests account deletion (C-001 `deleteCurrentUser`, NFR-019, NFR-031).
 *
 * The gateway revokes every session when it accepts the request. The local cookie stays just long
 * enough for the screen to state the accepted request and its 30-day window, then
 * `endDeletedSessionAction` clears it and opens Welcome (Screen 24 → Pending deletion, Flow 8).
 * A conflict means the request was already accepted elsewhere and follows the same path. Any other
 * failure leaves the account and the session untouched so the screen can offer a retry.
 */
export async function deleteAccountAction(): Promise<DeletionResult> {
  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const result = await owner.client.call("deleteCurrentUser");

  if (!result.ok) {
    if (result.failure.code === "conflict") {
      return { ok: true, alreadyPending: true };
    }
    // An expired session keeps the local cookie so the page can render the screen's own
    // sign-in state; the sign-in action below clears it before leaving for Welcome.
    return actionFailure(result.failure);
  }

  return { ok: true, alreadyPending: false };
}

/**
 * Clears an expired session and sends the owner to sign in, returning to this screen afterwards
 * (Screen 24 → Session expired, Flow 8).
 */
export async function resumeSignInAction(): Promise<void> {
  await clearSession();
  redirect(RETURN_PATH);
}

/**
 * Ends the session once the account is out of use (Screen 24 → Pending deletion).
 *
 * It covers both the request this screen just accepted and an account already marked deleted. The
 * page cannot clear the cookie itself, so the pending notice carries this action: it clears the
 * local session and opens Welcome without calling the gateway, because the account has no usable
 * session left to revoke (FEAT-015, Flow 8).
 */
export async function endDeletedSessionAction(): Promise<void> {
  await clearSession();
  redirect("/welcome");
}

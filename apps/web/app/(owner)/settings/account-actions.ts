"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { clearSession } from "../../../lib/auth/session";
import type { components } from "../../../lib/api/schema";

import { isValidTimeZone } from "./format";
import { actionFailure, ownerClient } from "./session";
import type { ActionResult } from "./types";

export interface ProfileInput {
  displayName: string;
  locale: "en-US" | "en-GB";
  timeZone: string;
}

/**
 * Saves the profile fields the owner may change (C-001 `updateCurrentUser`, Screen 18).
 *
 * The client checks the same rules for its disabled Save; this check is the server's own defence
 * before the write. The email, role, status, and attestation time stay server-owned.
 */
export async function updateProfileAction(input: ProfileInput): Promise<ActionResult> {
  const displayName = input.displayName.trim();
  if (displayName.length === 0 || displayName.length > 80) {
    return { ok: false, code: "invalid" };
  }
  if (input.locale !== "en-US" && input.locale !== "en-GB") {
    return { ok: false, code: "invalid" };
  }
  if (!isValidTimeZone(input.timeZone)) {
    return { ok: false, code: "invalid" };
  }

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["UpdateCurrentUserRequest"] = {
    displayName,
    locale: input.locale,
    timeZone: input.timeZone,
  };
  const result = await owner.client.call("updateCurrentUser", { body });
  if (!result.ok) return actionFailure(result.failure);

  // The shell shows the display name on every owner route, so the layout is the shared surface.
  revalidatePath("/", "layout");
  return { ok: true };
}

/**
 * Ends the session and returns to Welcome (C-001 `signOut`, NFR-019).
 *
 * The cookie is cleared even when the gateway cannot revoke the session, so a browser that is
 * offline or talking to an unavailable gateway is not left holding a bearer token.
 */
export async function signOutAction(): Promise<void> {
  const owner = await ownerClient();
  if (owner.ok) await owner.client.call("signOut");
  await clearSession();
  redirect("/welcome");
}

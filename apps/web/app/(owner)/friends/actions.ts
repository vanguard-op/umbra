"use server";

/**
 * Mutations for the friend area (C-001, FEAT-003).
 *
 * Every write validates the session and the payload here, whatever the client already checked. The
 * gateway emits EVT-005–EVT-008 for these operations (`services/api/app/friends/events.py`); the web
 * client does not re-dispatch them, so a funnel event is counted once.
 */
import { revalidatePath } from "next/cache";

import type { components } from "../../../lib/api/schema";

import { actionFailureCode, sessionClient } from "./action-support";
import type {
  CreateInviteResult,
  DecideFriendshipResult,
} from "./action-types";
import { isValidEmail } from "./format";

type ShadowConsentValue = "none" | "one_time" | "persistent";

function isShadowConsent(value: unknown): value is ShadowConsentValue {
  return value === "none" || value === "one_time" || value === "persistent";
}

export interface DecideFriendshipInput {
  friendshipId: string;
  accept: boolean;
  shadowConsent: string;
}

export interface CreateInviteInput {
  invitedEmail?: string;
}

/**
 * Accepts or declines a pending request with the chosen consent scope (Screen 10 → Accept/Decline).
 *
 * Only the addressee can decide; the gateway enforces that and the action maps its failure. A
 * repeated decision answers `conflict`, which the request card treats as already settled.
 */
export async function decideFriendshipAction(
  input: DecideFriendshipInput,
): Promise<DecideFriendshipResult> {
  if (
    typeof input.friendshipId !== "string" ||
    input.friendshipId.length === 0 ||
    !isShadowConsent(input.shadowConsent)
  ) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("decideFriendship", {
    path: { friendshipId: input.friendshipId },
    body: input.accept
      ? { status: "accepted", shadowConsent: input.shadowConsent }
      : { status: "declined" },
  });

  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/friends/requests");
  return { ok: true };
}

/**
 * Creates a single-use invitation, optionally addressed to an email (Screen 11).
 *
 * The plaintext token is returned once by C-001 and is kept only in the composer's memory; it never
 * reaches a URL, a server log, or browser storage.
 */
export async function createInviteAction(
  input: CreateInviteInput = {},
): Promise<CreateInviteResult> {
  const invitedEmail =
    typeof input.invitedEmail === "string" ? input.invitedEmail.trim() : "";

  if (invitedEmail.length > 0 && !isValidEmail(invitedEmail)) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  // C-001 declares `requestBody` optional for this operation, so the generated client's `BodyFor`
  // infers `never`. The body itself still comes from the generated schema and the client serialises
  // any `body` it receives; passing it through a typed variable keeps the contract shape checked.
  const body: components["schemas"]["CreateInviteRequest"] =
    invitedEmail.length > 0 ? { invitedEmail } : {};
  const options = { body };

  const result = await auth.client.call("createInvite", options);
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends/invite");
  return { ok: true, invite: result.data.invite, token: result.data.token };
}

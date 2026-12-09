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
  BlockFriendResult,
  CreateInviteResult,
  DecideFriendshipResult,
  RemoveFriendResult,
  UnblockFriendResult,
  UpdateConsentResult,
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
 * Blocks one person (FEAT-010, Screen 9 → Block confirmation). The block supersedes consent, so any
 * open thread becomes read-only and the friend row reads as blocked with Unblock in place of it.
 */
export async function blockFriendAction(input: {
  blockedUserId: string;
}): Promise<BlockFriendResult> {
  const blockedUserId =
    typeof input.blockedUserId === "string" ? input.blockedUserId.trim() : "";
  if (blockedUserId.length === 0) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("createBlock", {
    body: { blockedUserId },
  });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/threads");
  revalidatePath("/home");
  return { ok: true, block: result.data };
}

/**
 * Removes one block (FEAT-010). The friendship returns with consent none, so the thread stays
 * read-only until the recipient grants consent again.
 */
export async function unblockFriendAction(input: {
  blockId: string;
}): Promise<UnblockFriendResult> {
  const blockId = typeof input.blockId === "string" ? input.blockId.trim() : "";
  if (blockId.length === 0) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("deleteBlock", { path: { blockId } });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/threads");
  revalidatePath("/home");
  return { ok: true };
}

/**
 * Changes the shadow-consent scope on an accepted friendship (Screen 9 → Consent scope sheet;
 * FEAT-003). Only the addressee who granted it may change it; the gateway enforces that and the
 * sheet maps its failure. Setting the scope to none is the withdrawal path: the gateway closes the
 * pair's open threads in the same write, so both owners read the thread as read-only afterwards.
 */
export async function updateFriendshipConsentAction(input: {
  friendshipId: string;
  shadowConsent: string;
}): Promise<UpdateConsentResult> {
  const friendshipId =
    typeof input.friendshipId === "string" ? input.friendshipId.trim() : "";
  if (friendshipId.length === 0 || !isShadowConsent(input.shadowConsent)) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("updateFriendship", {
    path: { friendshipId },
    body: { shadowConsent: input.shadowConsent },
  });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  // Both owners read the same friendship record, so the new scope is the row badge on each side.
  revalidatePath("/friends");
  revalidatePath("/threads");
  revalidatePath("/home");
  return { ok: true, friendship: result.data };
}

/**
 * Removes a friend (Screen 9 → Remove friend confirmation; FEAT-003). Either owner may revoke the
 * friendship; its threads become read-only, any waiting approval can no longer act, and new shadow
 * contact is blocked (C-001 DELETE /v1/friendships/{friendshipId}). No notification is sent to the
 * other person, so the confirmation says so.
 */
export async function revokeFriendshipAction(input: {
  friendshipId: string;
}): Promise<RemoveFriendResult> {
  const friendshipId =
    typeof input.friendshipId === "string" ? input.friendshipId.trim() : "";
  if (friendshipId.length === 0) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("revokeFriendship", {
    path: { friendshipId },
  });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/friends/requests");
  revalidatePath("/threads");
  revalidatePath("/home");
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

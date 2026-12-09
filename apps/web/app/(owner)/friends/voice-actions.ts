"use server";

/**
 * Friendship voice writes for Screen 9 (FEAT-013, C-001 GET, PUT, and DELETE
 * /v1/friendships/{friendshipId}/voice).
 *
 * An override belongs to the bearer session's own shadow, so the write never reaches the other
 * person and never changes the shadow voice. The gateway does not emit EVT-038 for this resource, so
 * the friend sheet dispatches it once the write is confirmed.
 */
import { revalidatePath } from "next/cache";

import type { components } from "../../../lib/api/schema";
import { isVoiceSettings, type VoiceSettings } from "../../../lib/voice/model";

import { actionFailureCode, sessionClient } from "./action-support";
import type { ActionFailureCode } from "./action-types";

export type SaveFriendshipVoiceResult =
  | { ok: true; voice: components["schemas"]["FriendshipVoice"] }
  | { ok: false; code: ActionFailureCode };

export type RemoveFriendshipVoiceResult = { ok: true } | { ok: false; code: ActionFailureCode };

export type FriendshipVoicePreviewOutcome =
  | { ok: true; text: string; generated: boolean }
  | { ok: false; code: "unavailable" | "session" | "offline" };

function validFriendshipId(value: unknown): value is string {
  return typeof value === "string" && value.trim().length > 0;
}

/**
 * Creates or replaces the voice this friend hears (Screen 9 -> Friend voice sheet -> Save voice).
 *
 * Every field is required because PUT replaces the override as a whole, so a save either sets all
 * four choices or changes nothing.
 */
export async function saveFriendshipVoiceAction(input: {
  friendshipId: string;
  voice: VoiceSettings;
}): Promise<SaveFriendshipVoiceResult> {
  if (!validFriendshipId(input.friendshipId) || !isVoiceSettings(input.voice)) {
    return { ok: false, code: "invalid" };
  }

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const body: components["schemas"]["PutFriendshipVoiceRequest"] = {
    tone: input.voice.tone,
    formality: input.voice.formality,
    replyLength: input.voice.replyLength,
    emojiUse: input.voice.emojiUse,
  };
  const result = await auth.client.call("putFriendshipVoice", {
    path: { friendshipId: input.friendshipId },
    body,
  });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/threads");
  return { ok: true, voice: result.data };
}

/**
 * Removes the override so replies to this friend use the shadow voice again (Screen 9 -> Use my
 * default). The contract makes the delete idempotent, so a repeated removal still succeeds.
 */
export async function removeFriendshipVoiceAction(input: {
  friendshipId: string;
}): Promise<RemoveFriendshipVoiceResult> {
  if (!validFriendshipId(input.friendshipId)) return { ok: false, code: "invalid" };

  const auth = await sessionClient();
  if (!auth.ok) return { ok: false, code: auth.code };

  const result = await auth.client.call("deleteFriendshipVoice", {
    path: { friendshipId: input.friendshipId },
  });
  if (!result.ok) return { ok: false, code: actionFailureCode(result.failure) };

  revalidatePath("/friends");
  revalidatePath("/threads");
  return { ok: true };
}

/**
 * Samples the selected voice for the sheet's preview (FEAT-013).
 *
 * The preview names the tone the request carries; the sheet supplies the written example for all
 * four choices when the model cannot answer.
 */
export async function previewFriendshipVoiceAction(
  voice: VoiceSettings,
): Promise<FriendshipVoicePreviewOutcome> {
  if (!isVoiceSettings(voice)) return { ok: false, code: "unavailable" };

  const auth = await sessionClient();
  if (!auth.ok) {
    return { ok: false, code: auth.code === "session" ? "session" : "offline" };
  }

  const result = await auth.client.call("previewShadowReply", {
    body: { tone: voice.tone },
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") return { ok: false, code: "session" };
    if (result.failure.code === "network") return { ok: false, code: "offline" };
    return { ok: false, code: "unavailable" };
  }

  return { ok: true, text: result.data.text, generated: result.data.generated };
}
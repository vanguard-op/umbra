"use server";

/**
 * Shadow voice writes for Screen 18 (FEAT-013, C-001 PATCH /v1/shadows/me).
 *
 * The four voice fields travel together, so a save either applies every choice or changes nothing.
 * The gateway emits EVT-038 for a saved shadow voice (services/api/app/shadows/telemetry.py), so this
 * client does not re-dispatch it; the friendship voice has no server emitter and is dispatched by the
 * friend sheet instead.
 */
import { revalidatePath } from "next/cache";

import type { components } from "../../../lib/api/schema";
import { isVoiceSettings, type VoiceSettings } from "../../../lib/voice/model";

import { actionFailure, ownerClient } from "./session";
import type { ActionResult } from "./types";

export type VoicePreviewOutcome =
  | { ok: true; text: string; generated: boolean }
  | { ok: false; code: "unavailable" | "session" | "offline" };

/**
 * Saves the shadow's voice (Screen 18 -> Save voice).
 *
 * The screen checks the same four values before it enables Save; this check is the server's own
 * defence before the write (NFR-018). A later reply follows the new voice and messages already sent
 * stay unchanged, which is the contract's documented behaviour.
 */
export async function saveVoiceAction(voice: VoiceSettings): Promise<ActionResult> {
  if (!isVoiceSettings(voice)) return { ok: false, code: "invalid" };

  const owner = await ownerClient();
  if (!owner.ok) return actionFailure(owner.failure);

  const body: components["schemas"]["UpdateCurrentShadowRequest"] = {
    tone: voice.tone,
    formality: voice.formality,
    replyLength: voice.replyLength,
    emojiUse: voice.emojiUse,
  };
  const result = await owner.client.call("updateCurrentShadow", { body });
  if (!result.ok) return actionFailure(result.failure);

  revalidatePath("/settings");
  revalidatePath("/threads");
  revalidatePath("/home");
  return { ok: true };
}

/**
 * Asks for a sample reply in the selected voice (FEAT-013, Screen 18 -> Voice preview).
 *
 * C-001 carries the tone preset on this request; when the model cannot answer, the caller keeps the
 * owner's choices and shows a written example with the not-generated note.
 */
export async function previewVoiceAction(voice: VoiceSettings): Promise<VoicePreviewOutcome> {
  if (!isVoiceSettings(voice)) return { ok: false, code: "unavailable" };

  const owner = await ownerClient();
  if (!owner.ok) {
    return {
      ok: false,
      code: owner.failure.code === "unauthenticated" ? "session" : "offline",
    };
  }

  const result = await owner.client.call("previewShadowReply", {
    body: { tone: voice.tone },
  });
  if (!result.ok) {
    if (result.failure.code === "unauthenticated") return { ok: false, code: "session" };
    if (result.failure.code === "network") return { ok: false, code: "offline" };
    return { ok: false, code: "unavailable" };
  }

  return {
    ok: true,
    text: result.data.text,
    generated: result.data.generated,
  };
}
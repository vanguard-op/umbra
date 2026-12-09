/**
 * The shadow's voice settings, shared by the Settings section and the friend voice sheet
 * (FEAT-013, Screen 9, Screen 18).
 *
 * A voice is one preset plus the three adjustments schema.md declares on Shadow and FriendshipVoice.
 * The four values are validated here and again in each server action, and the preview fallback is
 * composed from them so a sample updates with every choice even when no model answered.
 */
import type { components } from "../api/schema";

export type VoiceTone = components["schemas"]["Shadow"]["tone"];
export type VoiceFormality = components["schemas"]["Shadow"]["formality"];
export type VoiceReplyLength = components["schemas"]["Shadow"]["replyLength"];
export type VoiceEmojiUse = components["schemas"]["Shadow"]["emojiUse"];

export interface VoiceSettings {
  readonly tone: VoiceTone;
  readonly formality: VoiceFormality;
  readonly replyLength: VoiceReplyLength;
  readonly emojiUse: VoiceEmojiUse;
}

export const VOICE_TONES: readonly VoiceTone[] = ["plain", "warm", "formal"];
export const VOICE_FORMALITIES: readonly VoiceFormality[] = ["casual", "neutral", "formal"];
export const VOICE_REPLY_LENGTHS: readonly VoiceReplyLength[] = [
  "brief",
  "balanced",
  "detailed",
];
export const VOICE_EMOJI_USES: readonly VoiceEmojiUse[] = ["never", "sparing", "frequent"];

/** The defaults schema.md declares for an account that has never touched its voice. */
export const DEFAULT_VOICE: VoiceSettings = {
  tone: "plain",
  formality: "neutral",
  replyLength: "balanced",
  emojiUse: "sparing",
};

/** The four settings a Shadow or FriendshipVoice carries. */
export function voiceFrom(source: {
  tone: VoiceTone;
  formality?: VoiceFormality | null;
  replyLength?: VoiceReplyLength | null;
  emojiUse?: VoiceEmojiUse | null;
}): VoiceSettings {
  return {
    tone: source.tone,
    formality: source.formality ?? DEFAULT_VOICE.formality,
    replyLength: source.replyLength ?? DEFAULT_VOICE.replyLength,
    emojiUse: source.emojiUse ?? DEFAULT_VOICE.emojiUse,
  };
}

export function isVoiceTone(value: unknown): value is VoiceTone {
  return typeof value === "string" && (VOICE_TONES as readonly string[]).includes(value);
}

export function isVoiceFormality(value: unknown): value is VoiceFormality {
  return (
    typeof value === "string" && (VOICE_FORMALITIES as readonly string[]).includes(value)
  );
}

export function isVoiceReplyLength(value: unknown): value is VoiceReplyLength {
  return (
    typeof value === "string" && (VOICE_REPLY_LENGTHS as readonly string[]).includes(value)
  );
}

export function isVoiceEmojiUse(value: unknown): value is VoiceEmojiUse {
  return typeof value === "string" && (VOICE_EMOJI_USES as readonly string[]).includes(value);
}

/** Narrows a payload crossing the server action boundary; every field is required. */
export function isVoiceSettings(value: unknown): value is VoiceSettings {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Record<string, unknown>;
  return (
    isVoiceTone(candidate.tone) &&
    isVoiceFormality(candidate.formality) &&
    isVoiceReplyLength(candidate.replyLength) &&
    isVoiceEmojiUse(candidate.emojiUse)
  );
}

export function sameVoice(left: VoiceSettings, right: VoiceSettings): boolean {
  return (
    left.tone === right.tone &&
    left.formality === right.formality &&
    left.replyLength === right.replyLength &&
    left.emojiUse === right.emojiUse
  );
}

/** The tone word a sentence uses, e.g. "Your shadow replies in a warm voice." */
export const VOICE_TONE_WORD: Readonly<Record<VoiceTone, string>> = {
  plain: "plain",
  warm: "warm",
  formal: "formal",
};

/**
 * A written sample reply for the selected voice (FEAT-013).
 *
 * It is the screen's declared "static sample reply": every one of the four choices changes what it
 * reads, and it is shown with the not-generated note. A generated preview replaces it when the model
 * answered.
 */
export function composeVoiceSample(voice: VoiceSettings): string {
  const opener =
    voice.tone === "warm"
      ? "Saturday sounds lovely."
      : voice.tone === "formal"
        ? "Saturday is suitable."
        : "Saturday works for me.";

  const body =
    voice.formality === "casual"
      ? {
          next: "I'll book the table for seven and send you the details.",
          extra: "If that time slips, I'll find another one.",
        }
      : voice.formality === "formal"
        ? {
            next: "I will reserve a table for seven o'clock and forward the details.",
            extra: "Should that time not suit, I will arrange an alternative.",
          }
        : {
            next: "I will book the table for seven and send you the details.",
            extra: "If the time changes, I will find another slot.",
          };

  const sentences: string[] = [opener];
  if (voice.replyLength !== "brief") sentences.push(body.next);
  if (voice.replyLength === "detailed") sentences.push(body.extra);

  if (voice.emojiUse === "sparing") {
    sentences[sentences.length - 1] = `${sentences[sentences.length - 1]} 🙂`;
  } else if (voice.emojiUse === "frequent") {
    // Frequent allows up to three emoji; the sample uses two so it never reads as decoration.
    sentences[0] = `${sentences[0]} 🙂`;
    sentences[sentences.length - 1] = `${sentences[sentences.length - 1]} 🎉`;
  }

  return sentences.join(" ");
}

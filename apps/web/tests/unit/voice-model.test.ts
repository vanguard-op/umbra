import { describe, expect, it } from "vitest";

import {
  DEFAULT_VOICE,
  VOICE_EMOJI_USES,
  VOICE_FORMALITIES,
  VOICE_REPLY_LENGTHS,
  VOICE_TONES,
  composeVoiceSample,
  isVoiceSettings,
  sameVoice,
  voiceFrom,
  type VoiceSettings,
} from "../../lib/voice/model";

const BASE: VoiceSettings = { ...DEFAULT_VOICE };

// FEAT-013: the preview follows the tone preset, formality, reply length, and emoji use.
describe("voice settings (FEAT-013)", () => {
  it("offers the three values schema.md declares for every choice", () => {
    expect(VOICE_TONES).toEqual(["plain", "warm", "formal"]);
    expect(VOICE_FORMALITIES).toEqual(["casual", "neutral", "formal"]);
    expect(VOICE_REPLY_LENGTHS).toEqual(["brief", "balanced", "detailed"]);
    expect(VOICE_EMOJI_USES).toEqual(["never", "sparing", "frequent"]);
  });

  it("reads the four settings off a Shadow, falling back to the documented defaults", () => {
    expect(
      voiceFrom({
        tone: "warm",
        formality: "casual",
        replyLength: "brief",
        emojiUse: "never",
      }),
    ).toEqual({ tone: "warm", formality: "casual", replyLength: "brief", emojiUse: "never" });
    expect(voiceFrom({ tone: "formal" })).toEqual({
      tone: "formal",
      formality: "neutral",
      replyLength: "balanced",
      emojiUse: "sparing",
    });
  });

  it("refuses an incomplete or unknown payload", () => {
    expect(isVoiceSettings(BASE)).toBe(true);
    expect(isVoiceSettings({ ...BASE, tone: "shouty" })).toBe(false);
    expect(isVoiceSettings({ tone: "plain" })).toBe(false);
    expect(isVoiceSettings(null)).toBe(false);
  });

  it("compares the four settings field by field", () => {
    expect(sameVoice(BASE, { ...BASE })).toBe(true);
    expect(sameVoice(BASE, { ...BASE, emojiUse: "never" })).toBe(false);
  });

  it("changes the sample for each of the four choices", () => {
    const plain = composeVoiceSample(BASE);
    const warm = composeVoiceSample({ ...BASE, tone: "warm" });
    const formal = composeVoiceSample({ ...BASE, tone: "formal" });
    const casual = composeVoiceSample({ ...BASE, formality: "casual" });
    const brief = composeVoiceSample({ ...BASE, replyLength: "brief" });
    const detailed = composeVoiceSample({ ...BASE, replyLength: "detailed" });
    const noEmoji = composeVoiceSample({ ...BASE, emojiUse: "never" });
    const frequent = composeVoiceSample({ ...BASE, emojiUse: "frequent" });

    expect(new Set([plain, warm, formal]).size).toBe(3);
    expect(casual).not.toBe(composeVoiceSample({ ...BASE, formality: "formal" }));
    expect(brief.length).toBeLessThan(detailed.length);
    expect(noEmoji).not.toMatch(/🙂|🎉/u);
    expect(frequent.match(/🙂|🎉/gu)?.length).toBeGreaterThan(
      composeVoiceSample(BASE).match(/🙂|🎉/gu)?.length ?? 0,
    );
  });

  it("keeps a brief sample to one sentence", () => {
    expect(composeVoiceSample({ ...BASE, replyLength: "brief", emojiUse: "never" })).toBe(
      "Saturday works for me.",
    );
  });
});
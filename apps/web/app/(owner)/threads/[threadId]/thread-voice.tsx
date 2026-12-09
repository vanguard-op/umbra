import { Icon } from "../../../../components/primitives";
import { VOICE_TONE_WORD } from "../../../../lib/voice/model";

import { fill, threadCopy } from "./thread-copy";
import type { ThreadVoice } from "./thread-types";

export interface ThreadVoiceIndicatorProps {
  readonly voice: ThreadVoice;
  /** The friend the override belongs to; unused when no override is set. */
  readonly friendName: string;
}

/**
 * Screen 8 → Voice indicator (FEAT-013).
 *
 * It names the voice the shadow uses in this conversation. When the friendship carries an override it
 * names that preset and says it is set for this friend, so the owner can tell why a reply here reads
 * differently from every other conversation.
 */
export function ThreadVoiceIndicator({ voice, friendName }: ThreadVoiceIndicatorProps) {
  const override = voice.overrideTone;

  return (
    <section
      aria-label={threadCopy.voice.label}
      className="flex items-start gap-2 rounded-sm border border-border px-3 py-2"
    >
      <Icon name="conversations" size="sm" className="mt-0.5 text-text-secondary" />
      <div className="flex min-w-0 flex-col gap-0.5">
        <p className="text-label text-text-primary">
          {override === null
            ? fill(threadCopy.voice.shadow, { tone: VOICE_TONE_WORD[voice.tone] })
            : fill(threadCopy.voice.override, {
                name: friendName,
                tone: VOICE_TONE_WORD[override],
                shadowTone: VOICE_TONE_WORD[voice.tone],
              })}
        </p>
      </div>
    </section>
  );
}
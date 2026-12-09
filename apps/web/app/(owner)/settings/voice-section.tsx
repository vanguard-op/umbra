"use client";

/**
 * Screen 18 -> Shadow voice (FEAT-013).
 *
 * The section holds the tone preset and the three adjustments, previews a sample beside them, and
 * saves all four together. The preview follows every choice: a generated reply when the model
 * answered, otherwise the written example composed from the same choices with the not-generated
 * note. A failed save keeps every choice the owner made and leaves the section usable.
 */
import { useEffect, useId, useRef, useState } from "react";

import { Alert } from "@/components/primitives/alert";
import { Button, ButtonLink } from "@/components/primitives/button";

import {
  DEFAULT_VOICE,
  composeVoiceSample,
  voiceFrom,
  type VoiceSettings,
} from "../../../lib/voice/model";
import { VoiceControls } from "../../../lib/voice/voice-controls";
import { VoicePreview, type VoicePreviewState } from "../../../lib/voice/voice-preview";

import { settingsCopy } from "./copy";
import type { ActionResult } from "./types";
import type { VoicePreviewOutcome } from "./voice-actions";
import type { components } from "../../../lib/api/schema";

type Shadow = components["schemas"]["Shadow"];

export interface VoiceSectionProps {
  /** The owner's shadow; null when its read failed, which shows the section's own retry. */
  readonly shadow: Shadow | null;
  readonly online: boolean;
  /** The shadow read failed, so the section shows its own retry (Screen 18 -> Screen Error). */
  readonly loadFailed?: boolean;
  readonly retryHref?: string;
  readonly onPreview: (voice: VoiceSettings) => Promise<VoicePreviewOutcome>;
  readonly onSave: (voice: VoiceSettings) => Promise<ActionResult>;
}

export function VoiceSection({
  shadow,
  online,
  loadFailed = false,
  retryHref = "/settings",
  onPreview,
  onSave,
}: VoiceSectionProps) {
  const headingId = useId();
  const requestRef = useRef(0);

  const unavailable = loadFailed || shadow === null;
  const [voice, setVoice] = useState<VoiceSettings>(() =>
    shadow === null ? DEFAULT_VOICE : voiceFrom(shadow),
  );
  const [preview, setPreview] = useState<VoicePreviewState>({ status: "loading" });
  const [pending, setPending] = useState(false);
  const [saved, setSaved] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  useEffect(() => {
    if (unavailable) return;
    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    setPreview({ status: "loading" });

    void onPreview(voice)
      .then((outcome) => {
        if (requestRef.current !== requestId) return;
        setPreview({
          status: "ready",
          // A generated reply follows the preset the model produced it in; the written example
          // follows all four choices, so it stands in whenever nothing was generated.
          text:
            outcome.ok && outcome.generated && outcome.text.trim().length > 0
              ? outcome.text
              : composeVoiceSample(voice),
          generated: outcome.ok && outcome.generated,
        });
      })
      .catch(() => {
        if (requestRef.current !== requestId) return;
        setPreview({ status: "ready", text: composeVoiceSample(voice), generated: false });
      });

    return () => {
      requestRef.current += 1;
    };
  }, [voice, onPreview, unavailable]);

  const canSave = online && !pending && !unavailable;

  async function submit(): Promise<void> {
    if (!canSave) return;
    setPending(true);
    setSaved(false);
    setFailure(null);
    const result = await onSave(voice);
    setPending(false);

    if (result.ok) {
      setSaved(true);
      return;
    }
    setFailure(
      result.code === "unauthenticated"
        ? settingsCopy.sessionEnded
        : result.code === "invalid"
          ? settingsCopy.voice.invalid
          : settingsCopy.voice.errorBody,
    );
  }

  return (
    <section id="voice" aria-labelledby={headingId} className="flex flex-col gap-5">
      <div className="flex flex-col gap-1">
        <h2 id={headingId} className="font-display text-heading-1 text-text-primary">
          {settingsCopy.voice.heading}
        </h2>
        <p className="text-body text-text-secondary">{settingsCopy.voice.intro}</p>
      </div>

      {unavailable ? (
        <Alert
          tone="error"
          title={settingsCopy.voice.loadError.title}
          action={
            <ButtonLink href={retryHref} variant="outline">
              {settingsCopy.voice.loadError.retry}
            </ButtonLink>
          }
        >
          {settingsCopy.voice.loadError.body}
        </Alert>
      ) : (
        <form
          className="flex flex-col gap-5"
          onSubmit={(event) => {
            event.preventDefault();
            void submit();
          }}
          noValidate
        >
          <VoiceControls
            value={voice}
            onChange={(next) => {
              setVoice(next);
              setSaved(false);
              setFailure(null);
            }}
            disabled={pending}
            groupPrefix="settings-voice"
          />
          <VoicePreview state={preview} />

          {saved ? <Alert tone="success">{settingsCopy.voice.saved}</Alert> : null}

          {failure === null ? null : (
            <Alert
              tone="error"
              title={settingsCopy.voice.error}
              action={
                <Button variant="outline" type="submit" disabled={!canSave}>
                  {settingsCopy.profile.retry}
                </Button>
              }
            >
              {failure}
            </Alert>
          )}

          {online ? null : (
            <p className="text-caption text-text-secondary">{settingsCopy.voice.offline}</p>
          )}

          <div>
            <Button type="submit" variant="secondary" isPending={pending} disabled={!canSave}>
              {pending ? settingsCopy.voice.saving : settingsCopy.voice.save}
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}
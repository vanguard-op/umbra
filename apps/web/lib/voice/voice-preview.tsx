"use client";

/**
 * The voice preview container (FEAT-013, Screens 9 and 18).
 *
 * It sits beside the four choices and always shows a sample: the generated reply when the model
 * answered, otherwise the written example composed from the selected settings with a note that it is
 * not generated.
 */
import { Skeleton } from "../../components/primitives/skeleton";

import { voiceOptionCopy } from "./copy";

export type VoicePreviewState =
  | { readonly status: "loading" }
  | { readonly status: "ready"; readonly text: string; readonly generated: boolean };

export interface VoicePreviewProps {
  readonly state: VoicePreviewState;
}

export function VoicePreview({ state }: VoicePreviewProps) {
  const loading = state.status === "loading";

  return (
    <div
      className="flex flex-col gap-3 rounded-md border border-border bg-surface-secondary p-4"
      aria-busy={loading || undefined}
    >
      <p className="text-label text-text-secondary">{voiceOptionCopy.preview.label}</p>
      {loading ? (
        <div className="flex flex-col gap-2" role="status">
          <span className="sr-only">{voiceOptionCopy.preview.loading}</span>
          <Skeleton shape="text" className="w-11/12" />
          <Skeleton shape="text" className="w-4/5" />
        </div>
      ) : (
        <>
          <p aria-live="polite" className="text-body-lg text-text-primary">
            {state.text}
          </p>
          <p className="text-caption text-text-secondary">
            {state.generated
              ? voiceOptionCopy.preview.generated
              : voiceOptionCopy.preview.static}
          </p>
        </>
      )}
    </div>
  );
}

"use client";

/**
 * Screen 9 -> Friend voice bottom sheet (FEAT-013, C-001 PUT and DELETE
 * /v1/friendships/{friendshipId}/voice).
 *
 * The sheet starts on the friend's override, or on the shadow voice and an inherit note when the
 * friend has none. It previews a sample beside the four choices, saves all four together, and offers
 * "Use my default" only when an override exists, because that is the action that removes one. A
 * failed write keeps the sheet open with the values the owner chose.
 */
import { useEffect, useId, useRef, useState } from "react";

import { Alert, Button, Dialog } from "../../../components/primitives";
import { composeVoiceSample, type VoiceSettings } from "../../../lib/voice/model";
import { VoiceControls } from "../../../lib/voice/voice-controls";
import { VoicePreview, type VoicePreviewState } from "../../../lib/voice/voice-preview";

import type { ActionFailureCode } from "./action-types";
import { friendsCopy, requestsCopy } from "./copy";
import {
  previewFriendshipVoiceAction,
  removeFriendshipVoiceAction,
  saveFriendshipVoiceAction,
} from "./voice-actions";
import type { FriendshipVoicePreviewOutcome } from "./voice-actions";
import { useOnline } from "./use-online";

export interface FriendVoiceSaved {
  /** The voice now in use: the saved override, or the shadow voice after a removal. */
  readonly voice: VoiceSettings;
  /** True when the owner removed the override instead of saving one. */
  readonly removed: boolean;
}

export interface FriendVoiceSheetProps {
  readonly friendshipId: string;
  readonly name: string;
  /** The override already set for this friend, or null when the friend inherits. */
  readonly initial: VoiceSettings | null;
  /** The owner's shadow voice, which an inherited friend reads. */
  readonly shadowVoice: VoiceSettings;
  readonly open: boolean;
  readonly onClose: () => void;
  readonly onSaved: (result: FriendVoiceSaved) => void;
  readonly onPreview?: (voice: VoiceSettings) => Promise<FriendshipVoicePreviewOutcome>;
  readonly onSave?: (input: {
    friendshipId: string;
    voice: VoiceSettings;
  }) => Promise<{ ok: true } | { ok: false; code: ActionFailureCode }>;
  readonly onRemove?: (input: {
    friendshipId: string;
  }) => Promise<{ ok: true } | { ok: false; code: ActionFailureCode }>;
}

function failureCopy(code: ActionFailureCode): string {
  if (code === "offline") return requestsCopy.actionErrors.offline;
  if (code === "session") return requestsCopy.actionErrors.session;
  if (code === "forbidden") return friendsCopy.voice.forbidden;
  return friendsCopy.voice.saveError;
}

export function FriendVoiceSheet({
  friendshipId,
  name,
  initial,
  shadowVoice,
  open,
  onClose,
  onSaved,
  onPreview = previewFriendshipVoiceAction,
  onSave = saveFriendshipVoiceAction,
  onRemove = removeFriendshipVoiceAction,
}: FriendVoiceSheetProps) {
  const online = useOnline();
  const groupPrefix = useId();
  const requestRef = useRef(0);

  const [voice, setVoice] = useState<VoiceSettings>(initial ?? shadowVoice);
  const [preview, setPreview] = useState<VoicePreviewState>({ status: "loading" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Reopening the sheet for another friend, or after a save, starts from the record again.
  useEffect(() => {
    if (!open) return;
    setVoice(initial ?? shadowVoice);
    setError(null);
  }, [open, friendshipId, initial, shadowVoice]);

  useEffect(() => {
    if (!open) return;
    const requestId = requestRef.current + 1;
    requestRef.current = requestId;
    setPreview({ status: "loading" });

    void onPreview(voice)
      .then((outcome) => {
        if (requestRef.current !== requestId) return;
        setPreview({
          status: "ready",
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
  }, [open, voice, onPreview]);

  const hasOverride = initial !== null;

  async function save(): Promise<void> {
    if (busy || !online) return;
    setBusy(true);
    setError(null);
    const result = await onSave({ friendshipId, voice });
    setBusy(false);
    if (!result.ok) {
      setError(failureCopy(result.code));
      return;
    }
    onSaved({ voice, removed: false });
  }

  async function remove(): Promise<void> {
    if (busy || !online) return;
    setBusy(true);
    setError(null);
    const result = await onRemove({ friendshipId });
    setBusy(false);
    if (!result.ok) {
      setError(failureCopy(result.code));
      return;
    }
    onSaved({ voice: shadowVoice, removed: true });
  }

  return (
    <Dialog
      open={open}
      onClose={() => {
        if (!busy) onClose();
      }}
      title={friendsCopy.voice.title(name)}
      description={
        hasOverride ? friendsCopy.voice.body(name) : friendsCopy.voice.inheritBody(name)
      }
      dismissLabel={friendsCopy.voice.cancel}
      footer={
        <>
          {hasOverride ? (
            <Button variant="ghost" onClick={() => void remove()} disabled={busy || !online}>
              {busy ? friendsCopy.voice.saving : friendsCopy.voice.useDefault}
            </Button>
          ) : null}
          <Button variant="ghost" onClick={onClose} disabled={busy}>
            {friendsCopy.voice.cancel}
          </Button>
          <Button
            variant="secondary"
            onClick={() => void save()}
            isPending={busy}
            disabled={!online}
          >
            {busy ? friendsCopy.voice.saving : friendsCopy.voice.save}
          </Button>
        </>
      }
    >
      {/* A failed write is announced at the top of the sheet, where it stays in view while the
          owner compares the choices they kept. */}
      {error === null ? null : <Alert tone="error">{error}</Alert>}

      {online ? null : (
        <p role="status" className="text-caption text-text-secondary">
          {friendsCopy.voice.offline}
        </p>
      )}

      {hasOverride ? null : (
        <p className="text-caption text-text-secondary">
          {friendsCopy.voice.inheritNote(shadowVoice.tone)}
        </p>
      )}

      <VoiceControls
        value={voice}
        onChange={(next) => {
          setVoice(next);
          setError(null);
        }}
        disabled={busy}
        groupPrefix={groupPrefix}
        variant="compact"
      />

      <VoicePreview state={preview} />
    </Dialog>
  );
}